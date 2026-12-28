from __future__ import annotations

import csv
import hashlib
import json
import os
import statistics
import time
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

TRIALS = int(os.environ.get("EHR_BENCH_TRIALS", "50"))


def summarize(values: list[float]) -> dict[str, float]:
    mean = statistics.fmean(values)
    return {
        "n": len(values),
        "mean_ms": mean,
        "median_ms": statistics.median(values),
        "std_ms": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min_ms": min(values),
        "max_ms": max(values),
        "p95_ms": sorted(values)[max(0, int(0.95 * len(values) + 0.999999) - 1)],
    }


def bench(data: bytes, label: str) -> list[dict]:
    aes_key = AESGCM.generate_key(bit_length=256)
    rows = []
    for _ in range(TRIALS):
        t = time.perf_counter_ns()
        nonce = os.urandom(12)
        ct = AESGCM(aes_key).encrypt(nonce, data, None)
        enc_ms = (time.perf_counter_ns() - t) / 1e6

        t = time.perf_counter_ns()
        digest = hashlib.sha256(nonce + ct).hexdigest()
        hash_ms = (time.perf_counter_ns() - t) / 1e6

        t = time.perf_counter_ns()
        pt = AESGCM(aes_key).decrypt(nonce, ct, None)
        dec_ms = (time.perf_counter_ns() - t) / 1e6
        assert pt == data and len(digest) == 64
        rows.append({"encrypt_ms": enc_ms, "hash_ms": hash_ms, "decrypt_ms": dec_ms})
    out = []
    for metric in ["encrypt_ms", "hash_ms", "decrypt_ms"]:
        st = summarize([r[metric] for r in rows])
        out.append({"payload": label, "bytes": len(data), "operation": metric, **st})
    return out


def main() -> None:
    ehr = (ROOT / "ehr" / "data" / "EHR.csv").read_bytes()
    cases = [
        ("EHR.csv (synthetic dataset)", ehr),
        ("100 KB record", b"x" * (100 * 1024)),
        ("1 MB batch", b"x" * (1 * 1024 * 1024)),
        ("5 MB batch", b"x" * (5 * 1024 * 1024)),
    ]
    results = []
    for label, data in cases:
        res = bench(data, label)
        results.extend(res)
        print(f"\n{label} ({len(data)} bytes, n={TRIALS})")
        for r in res:
            print(
                f"  {r['operation']:<12} mean={r['mean_ms']:.3f} ms "
                f"median={r['median_ms']:.3f} std={r['std_ms']:.3f}"
            )
    with open(RESULTS_DIR / "ehr_operations_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    with open(RESULTS_DIR / "ehr_operations_summary.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("\nSaved benchmarks/results/ehr_operations_summary.csv")


if __name__ == "__main__":
    main()
