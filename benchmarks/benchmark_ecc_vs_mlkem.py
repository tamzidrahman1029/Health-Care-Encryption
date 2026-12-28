from __future__ import annotations

import base64
import csv
import gc
import json
import math
import os
import random
import statistics
import sys
import time
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, mlkem
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
sys.path.insert(0, str(ROOT / "crypto"))

from hybrid_kem import ECC_CURVE, _derive_hybrid_key

RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

N_TRIALS = int(os.environ.get("BENCH_TRIALS", "500"))
WARMUP = int(os.environ.get("BENCH_WARMUP", "25"))

with open(ROOT / "crypto" / "keys" / "aes_key.txt", "r") as f:
    AES_KEY = base64.b64decode(f.read().strip())

ECC_INFO = b"ECC AES key protection"
MLKEM_INFO = b"ML-KEM AES-256 key protection"

ECC_RECIPIENT_PRIVATE = ec.generate_private_key(ECC_CURVE)
ECC_RECIPIENT_PUBLIC = ECC_RECIPIENT_PRIVATE.public_key()
ECC_RECIPIENT_PUBLIC_RAW = ECC_RECIPIENT_PUBLIC.public_bytes(
    serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
)
MLKEM_RECIPIENT_PRIVATE = mlkem.MLKEM768PrivateKey.generate()
MLKEM_RECIPIENT_PUBLIC = MLKEM_RECIPIENT_PRIVATE.public_key()


def _ms(start_ns: int, end_ns: int) -> float:
    return (end_ns - start_ns) / 1_000_000.0


# ---------------------------------------------------------------------------
# Standalone ECC P-256 pipeline
# ---------------------------------------------------------------------------
def ecc_protect() -> tuple[float, dict[str, float]]:
    c: dict[str, float] = {}
    t_total = time.perf_counter_ns()

    t = time.perf_counter_ns()
    recipient_private = ec.generate_private_key(ECC_CURVE)
    recipient_public = recipient_private.public_key()
    c["key_generation"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    ephemeral_private = ec.generate_private_key(ECC_CURVE)
    eph_pub_raw = ephemeral_private.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    shared_secret = ephemeral_private.exchange(ec.ECDH(), recipient_public)
    c["encapsulation"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    wrapping_key = HKDF(
        hashes.SHA256(), 32, salt=None, info=ECC_INFO
    ).derive(shared_secret)
    c["kdf"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    nonce = os.urandom(12)
    package = eph_pub_raw + nonce + AESGCM(wrapping_key).encrypt(
        nonce, AES_KEY, eph_pub_raw
    )
    c["wrap"] = _ms(t, time.perf_counter_ns())

    c["total_protect_e2e"] = _ms(t_total, time.perf_counter_ns())
    c["total_protect_sum"] = (
        c["key_generation"] + c["encapsulation"] + c["kdf"] + c["wrap"]
    )
    return c["total_protect_e2e"], c


def ecc_recover(package: bytes) -> tuple[bytes, dict[str, float]]:
    c: dict[str, float] = {}
    t_total = time.perf_counter_ns()
    eph_pub_raw = package[:65]
    nonce = package[65:77]
    wrapped = package[77:]

    t = time.perf_counter_ns()
    eph_pub = ec.EllipticCurvePublicKey.from_encoded_point(ECC_CURVE, eph_pub_raw)
    shared_secret = ECC_RECIPIENT_PRIVATE.exchange(ec.ECDH(), eph_pub)
    c["decapsulation"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    wrapping_key = HKDF(
        hashes.SHA256(), 32, salt=None, info=ECC_INFO
    ).derive(shared_secret)
    c["recover_kdf"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    recovered = AESGCM(wrapping_key).decrypt(nonce, wrapped, eph_pub_raw)
    c["unwrap"] = _ms(t, time.perf_counter_ns())

    c["total_recover_e2e"] = _ms(t_total, time.perf_counter_ns())
    c["total_recover_sum"] = c["decapsulation"] + c["recover_kdf"] + c["unwrap"]
    return recovered, c


def ecc_protect_for_recovery() -> bytes:
    ephemeral_private = ec.generate_private_key(ECC_CURVE)
    eph_pub_raw = ephemeral_private.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    shared_secret = ephemeral_private.exchange(ec.ECDH(), ECC_RECIPIENT_PUBLIC)
    wrapping_key = HKDF(
        hashes.SHA256(), 32, salt=None, info=ECC_INFO
    ).derive(shared_secret)
    nonce = os.urandom(12)
    return eph_pub_raw + nonce + AESGCM(wrapping_key).encrypt(
        nonce, AES_KEY, eph_pub_raw
    )


# ---------------------------------------------------------------------------
# Standalone ML-KEM-768 pipeline
# ---------------------------------------------------------------------------
def mlkem_protect() -> tuple[float, dict[str, float]]:
    c: dict[str, float] = {}
    t_total = time.perf_counter_ns()

    t = time.perf_counter_ns()
    recipient_private = mlkem.MLKEM768PrivateKey.generate()
    recipient_public = recipient_private.public_key()
    c["key_generation"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    shared_secret, kem_ct = recipient_public.encapsulate()
    c["encapsulation"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    wrapping_key = HKDF(
        hashes.SHA256(), 32, salt=None, info=MLKEM_INFO
    ).derive(shared_secret)
    c["kdf"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    nonce = os.urandom(12)
    package = kem_ct + nonce + AESGCM(wrapping_key).encrypt(
        nonce, AES_KEY, kem_ct
    )
    c["wrap"] = _ms(t, time.perf_counter_ns())

    c["total_protect_e2e"] = _ms(t_total, time.perf_counter_ns())
    c["total_protect_sum"] = (
        c["key_generation"] + c["encapsulation"] + c["kdf"] + c["wrap"]
    )
    return c["total_protect_e2e"], c


def mlkem_recover(package: bytes) -> tuple[bytes, dict[str, float]]:
    c: dict[str, float] = {}
    t_total = time.perf_counter_ns()
    kem_ct = package[:1088]
    nonce = package[1088:1100]
    wrapped = package[1100:]

    t = time.perf_counter_ns()
    shared_secret = MLKEM_RECIPIENT_PRIVATE.decapsulate(kem_ct)
    c["decapsulation"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    wrapping_key = HKDF(
        hashes.SHA256(), 32, salt=None, info=MLKEM_INFO
    ).derive(shared_secret)
    c["recover_kdf"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    recovered = AESGCM(wrapping_key).decrypt(nonce, wrapped, kem_ct)
    c["unwrap"] = _ms(t, time.perf_counter_ns())

    c["total_recover_e2e"] = _ms(t_total, time.perf_counter_ns())
    c["total_recover_sum"] = c["decapsulation"] + c["recover_kdf"] + c["unwrap"]
    return recovered, c


def mlkem_protect_for_recovery() -> bytes:
    shared_secret, kem_ct = MLKEM_RECIPIENT_PUBLIC.encapsulate()
    wrapping_key = HKDF(
        hashes.SHA256(), 32, salt=None, info=MLKEM_INFO
    ).derive(shared_secret)
    nonce = os.urandom(12)
    return kem_ct + nonce + AESGCM(wrapping_key).encrypt(nonce, AES_KEY, kem_ct)


# ---------------------------------------------------------------------------
# Hybrid ECC P-256 + ML-KEM-768 pipeline
# ---------------------------------------------------------------------------
def hybrid_protect() -> tuple[float, dict[str, float]]:
    c: dict[str, float] = {}
    t_total = time.perf_counter_ns()

    t = time.perf_counter_ns()
    ecc_private = ec.generate_private_key(ECC_CURVE)
    ecc_public = ecc_private.public_key()
    mlkem_private = mlkem.MLKEM768PrivateKey.generate()
    mlkem_public = mlkem_private.public_key()
    c["key_generation"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    ephemeral_private = ec.generate_private_key(ECC_CURVE)
    eph_pub_raw = ephemeral_private.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    ss_ecc = ephemeral_private.exchange(ec.ECDH(), ecc_public)
    ss_kem, kem_ct = mlkem_public.encapsulate()
    c["encapsulation"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    hybrid_key = _derive_hybrid_key(ss_ecc, ss_kem, eph_pub_raw, kem_ct)
    c["kdf"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    nonce = os.urandom(12)
    header = b"\x01" + eph_pub_raw + kem_ct
    package = header + nonce + AESGCM(hybrid_key).encrypt(
        nonce, AES_KEY, header
    )
    c["wrap"] = _ms(t, time.perf_counter_ns())

    c["total_protect_e2e"] = _ms(t_total, time.perf_counter_ns())
    c["total_protect_sum"] = (
        c["key_generation"] + c["encapsulation"] + c["kdf"] + c["wrap"]
    )
    return c["total_protect_e2e"], c


def hybrid_recover(package: bytes) -> tuple[bytes, dict[str, float]]:
    c: dict[str, float] = {}
    t_total = time.perf_counter_ns()
    header = package[:1154]
    eph_pub_raw = header[1:66]
    kem_ct = header[66:1154]
    nonce = package[1154:1166]
    wrapped = package[1166:]

    t = time.perf_counter_ns()
    eph_pub = ec.EllipticCurvePublicKey.from_encoded_point(ECC_CURVE, eph_pub_raw)
    ss_ecc = HYBRID_ECC_PRIVATE.exchange(ec.ECDH(), eph_pub)
    ss_kem = HYBRID_MLKEM_PRIVATE.decapsulate(kem_ct)
    c["decapsulation"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    hybrid_key = _derive_hybrid_key(ss_ecc, ss_kem, eph_pub_raw, kem_ct)
    c["recover_kdf"] = _ms(t, time.perf_counter_ns())

    t = time.perf_counter_ns()
    recovered = AESGCM(hybrid_key).decrypt(nonce, wrapped, header)
    c["unwrap"] = _ms(t, time.perf_counter_ns())

    c["total_recover_e2e"] = _ms(t_total, time.perf_counter_ns())
    c["total_recover_sum"] = c["decapsulation"] + c["recover_kdf"] + c["unwrap"]
    return recovered, c


HYBRID_ECC_PRIVATE = ec.generate_private_key(ECC_CURVE)
HYBRID_ECC_PUBLIC = HYBRID_ECC_PRIVATE.public_key()
HYBRID_MLKEM_PRIVATE = mlkem.MLKEM768PrivateKey.generate()
HYBRID_MLKEM_PUBLIC = HYBRID_MLKEM_PRIVATE.public_key()


def hybrid_protect_for_recovery() -> bytes:
    ephemeral_private = ec.generate_private_key(ECC_CURVE)
    eph_pub_raw = ephemeral_private.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    ss_ecc = ephemeral_private.exchange(ec.ECDH(), HYBRID_ECC_PUBLIC)
    ss_kem, kem_ct = HYBRID_MLKEM_PUBLIC.encapsulate()
    hybrid_key = _derive_hybrid_key(ss_ecc, ss_kem, eph_pub_raw, kem_ct)
    header = b"\x01" + eph_pub_raw + kem_ct
    nonce = os.urandom(12)
    return header + nonce + AESGCM(hybrid_key).encrypt(nonce, AES_KEY, header)


SCHEMES = {
    "ECC-P256": {
        "protect": ecc_protect,
        "recover": ecc_recover,
        "make_pkg": ecc_protect_for_recovery,
    },
    "ML-KEM-768": {
        "protect": mlkem_protect,
        "recover": mlkem_recover,
        "make_pkg": mlkem_protect_for_recovery,
    },
    "Hybrid-ECC-MLKEM768": {
        "protect": hybrid_protect,
        "recover": hybrid_recover,
        "make_pkg": hybrid_protect_for_recovery,
    },
}


def summarize(values: list[float]) -> dict[str, float]:
    n = len(values)
    mean = statistics.fmean(values)
    std = statistics.stdev(values) if n > 1 else 0.0
    half = 1.96 * std / math.sqrt(n) if n > 1 else 0.0
    s = sorted(values)
    p95_index = min(n - 1, max(0, int(math.ceil(0.95 * n)) - 1))
    return {
        "n": n,
        "mean_ms": mean,
        "median_ms": statistics.median(values),
        "std_ms": std,
        "min_ms": min(values),
        "max_ms": max(values),
        "p95_ms": s[p95_index],
        "ci95_half_ms": half,
    }


def main() -> None:
    random.seed(42)
    scheme_names = list(SCHEMES.keys())

    # Warm up all schemes and verify round-trip correctness before timing.
    for name in scheme_names:
        s = SCHEMES[name]
        for _ in range(WARMUP):
            _, pc = s["protect"]()
        pkg = s["make_pkg"]()
        rec, _ = s["recover"](pkg)
        if rec != AES_KEY:
            raise RuntimeError(f"{name} recovery verification failed")
    print(f"Warm-up complete ({WARMUP} iterations/scheme); correctness verified.")

    raw_rows: list[dict[str, object]] = []
    # Each trial: for each scheme, protect (with components), create package for
    # recovery, and recover (with components). Order rotates every trial.
    samples: dict[str, dict[str, list[float]]] = {
        name: {} for name in scheme_names
    }

    def add(name: str, stage: str, ms: float) -> None:
        samples[name].setdefault(stage, []).append(ms)

    gc.collect()
    gc.disable()
    try:
        for trial in range(N_TRIALS):
            offset = trial % len(scheme_names)
            order = scheme_names[offset:] + scheme_names[:offset]
            for name in order:
                scheme = SCHEMES[name]
                _, protect_comp = scheme["protect"]()
                pkg = scheme["make_pkg"]()
                recovered, recover_comp = scheme["recover"](pkg)
                if recovered != AES_KEY:
                    raise RuntimeError(f"{name} recovery mismatch at trial {trial}")
                for stage, value in protect_comp.items():
                    add(name, stage, value)
                for stage, value in recover_comp.items():
                    add(name, stage, value)
                raw_rows.append(
                    {
                        "trial": trial,
                        "scheme": name,
                        **{f"protect_{k}_ms": v for k, v in protect_comp.items()},
                        **{f"recover_{k}_ms": v for k, v in recover_comp.items()},
                    }
                )
    finally:
        gc.enable()

    # Raw CSV is wide per-trial; also write long format for easy analysis.
    raw_path = RESULTS_DIR / "crypto_benchmark_raw.csv"
    with open(raw_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(raw_rows[0].keys()))
        writer.writeheader()
        writer.writerows(raw_rows)

    summary_rows = []
    summary_json = {}
    for name in scheme_names:
        summary_json[name] = {}
        for stage, values in samples[name].items():
            st = summarize(values)
            summary_json[name][stage] = st
            summary_rows.append({"scheme": name, "stage": stage, **st})

    summary_path = RESULTS_DIR / "crypto_benchmark_summary.csv"
    with open(summary_path, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "scheme",
            "stage",
            "n",
            "mean_ms",
            "median_ms",
            "std_ms",
            "min_ms",
            "max_ms",
            "p95_ms",
            "ci95_half_ms",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in summary_rows:
            writer.writerow(row)

    with open(RESULTS_DIR / "crypto_benchmark_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary_json, f, indent=2)

    # Console report
    print(f"\nInterleaved benchmark complete: {N_TRIALS} trials per scheme\n")
    header = (
        f"{'Scheme':<22} {'Stage':<26} {'Mean':>9} {'Median':>9} "
        f"{'StdDev':>9} {'Min':>9} {'Max':>9}"
    )
    print(header)
    print("-" * len(header))
    for row in summary_rows:
        print(
            f"{row['scheme']:<22} {row['stage']:<26} "
            f"{row['mean_ms']:>9.4f} {row['median_ms']:>9.4f} "
            f"{row['std_ms']:>9.4f} {row['min_ms']:>9.4f} {row['max_ms']:>9.4f}"
        )

    print("\nTotal consistency check (sum of components vs measured E2E):")
    for name in scheme_names:
        for kind in ("protect", "recover"):
            mean_sum = summary_json[name][f"total_{kind}_sum"]["mean_ms"]
            mean_e2e = summary_json[name][f"total_{kind}_e2e"]["mean_ms"]
            diff = abs(mean_e2e - mean_sum)
            pct = (diff / mean_e2e * 100.0) if mean_e2e else 0.0
            print(
                f"  {name:<22} {kind:<8} sum={mean_sum:.4f} ms  "
                f"e2e={mean_e2e:.4f} ms  diff={diff:.4f} ms ({pct:.2f}%)"
            )

    print(f"\nSaved: {raw_path}")
    print(f"Saved: {summary_path}")


if __name__ == "__main__":
    main()

