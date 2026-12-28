from __future__ import annotations

import base64
import csv
import hashlib
import json
import os
import sys
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
sys.path.insert(0, str(ROOT / "crypto"))

from hybrid_kem import (
    generate_recipient_keypair,
    hybrid_unwrap_key,
    hybrid_wrap_key,
)

RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

with open(ROOT / "crypto" / "keys" / "aes_key.txt", "r") as f:
    AES_KEY = base64.b64decode(f.read().strip())


def expect_failure(fn) -> tuple[bool, str]:
    try:
        fn()
        return False, "operation unexpectedly succeeded"
    except (InvalidTag, ValueError) as exc:
        return True, type(exc).__name__


def main() -> None:
    tests = []
    keys = generate_recipient_keypair()
    package = hybrid_wrap_key(keys.ecc_public, keys.mlkem_public, AES_KEY)

    # 1. Correct roundtrip
    ok = hybrid_unwrap_key(keys, package) == AES_KEY
    tests.append(
        {
            "test": "T1_correct_hybrid_roundtrip",
            "expected": "success",
            "passed": ok,
            "detail": "recovered key matches original AES-256 key",
        }
    )

    # 2-4. Wrong branch keys
    other_keys = generate_recipient_keypair()
    wrong_ecc_only = type(keys)(
        ecc_private=other_keys.ecc_private, mlkem_private=keys.mlkem_private
    )
    wrong_mlkem_only = type(keys)(
        ecc_private=keys.ecc_private, mlkem_private=other_keys.mlkem_private
    )
    wrong_both = other_keys
    for label, kp in [
        ("T2_wrong_ECC_key_correct_MLKEM_key", wrong_ecc_only),
        ("T3_correct_ECC_key_wrong_MLKEM_key", wrong_mlkem_only),
        ("T4_both_branch_keys_wrong", wrong_both),
    ]:
        passed, detail = expect_failure(lambda kp=kp: hybrid_unwrap_key(kp, package))
        tests.append(
            {
                "test": label,
                "expected": "failure",
                "passed": passed,
                "detail": detail,
            }
        )

    # 5-8. Tampering with package fields
    def tamper(offset: int) -> bytes:
        ba = bytearray(package)
        ba[offset] ^= 0x01
        return bytes(ba)

    tamper_cases = [
        ("T5_tampered_ephemeral_ECC_public_key", 10),  # within eph_pub (1..65)
        ("T6_tampered_MLKEM_ciphertext", 1 + 65 + 100),  # within kem_ct
        ("T7_tampered_AES_GCM_nonce", 1 + 65 + 1088 + 3),  # within nonce
        ("T8_tampered_wrapped_AES_key", 1 + 65 + 1088 + 12 + 5),  # within ct/tag
    ]
    for label, offset in tamper_cases:
        tampered = tamper(offset)
        passed, detail = expect_failure(
            lambda tampered=tampered: hybrid_unwrap_key(keys, tampered)
        )
        tests.append(
            {
                "test": label,
                "expected": "failure",
                "passed": passed,
                "detail": detail,
            }
        )

    # 9. Transcript splicing between two valid packages
    package2 = hybrid_wrap_key(keys.ecc_public, keys.mlkem_public, AES_KEY)
    header_len = 1 + 65 + 1088
    spliced = package[:header_len] + package2[header_len:]
    passed, detail = expect_failure(lambda: hybrid_unwrap_key(keys, spliced))
    tests.append(
        {
            "test": "T9_spliced_transcript_packages",
            "expected": "failure",
            "passed": passed,
            "detail": detail,
        }
    )

    # 10. Freshness: fresh ephemeral keys/nonces -> distinct packages
    distinct = package != package2
    tests.append(
        {
            "test": "T10_fresh_ephemeral_and_nonce",
            "expected": "distinct_packages",
            "passed": distinct,
            "detail": "two encapsulations produce different packages",
        }
    )

    # 11. EHR payload tamper detection (AES-GCM over actual synthetic EHR sample)
    sample = (ROOT / "ehr" / "data" / "EHR.csv").read_bytes()[:4096]
    nonce = os.urandom(12)
    ct = AESGCM(AES_KEY).encrypt(nonce, sample, None)
    tampered_ct = bytearray(ct)
    tampered_ct[0] ^= 0x80
    passed, detail = expect_failure(
        lambda: AESGCM(AES_KEY).decrypt(nonce, bytes(tampered_ct), None)
    )
    tests.append(
        {
            "test": "T11_EHR_ciphertext_tamper_detection",
            "expected": "failure",
            "passed": passed,
            "detail": detail,
        }
    )

    # 12. Wrong AES key decryption fails
    wrong_key = os.urandom(32)
    passed, detail = expect_failure(
        lambda: AESGCM(wrong_key).decrypt(nonce, ct, None)
    )
    tests.append(
        {
            "test": "T12_wrong_AES_key_decryption",
            "expected": "failure",
            "passed": passed,
            "detail": detail,
        }
    )

    all_passed = all(t["passed"] for t in tests)
    summary = {
        "total": len(tests),
        "passed": sum(1 for t in tests if t["passed"]),
        "all_passed": all_passed,
        "hybrid_package_bytes": len(package),
        "tests": tests,
    }
    with open(RESULTS_DIR / "security_tests_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    with open(
        RESULTS_DIR / "security_tests_summary.csv", "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=["test", "expected", "passed", "detail"])
        writer.writeheader()
        writer.writerows(tests)

    print(f"Security tests: {summary['passed']}/{summary['total']} passed")
    for t in tests:
        status = "PASS" if t["passed"] else "FAIL"
        print(f"  [{status}] {t['test']} ({t['detail']})")
    if not all_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
