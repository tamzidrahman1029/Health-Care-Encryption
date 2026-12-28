from __future__ import annotations

import csv
import hashlib
import json
import os
import multiprocessing as mp
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from web3 import Web3

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
sys.path.insert(0, str(ROOT / "crypto"))

from hybrid_kem import (
    generate_recipient_keypair,
    hybrid_unwrap_key,
    hybrid_wrap_key,
    keypair_from_bytes,
    keypair_to_bytes,
)

RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
RPC_URL = os.environ.get("RPC_URL", "http://127.0.0.1:8545")
PAYLOAD_SIZE = int(os.environ.get("PAYLOAD_BYTES", str(50 * 1024)))
TRANSFERS_PER_HOSPITAL = int(os.environ.get("TRANSFERS_PER_HOSPITAL", "10"))


def summarize(values: list[float]) -> dict[str, float]:
    n = len(values)
    mean = statistics.fmean(values)
    std = statistics.stdev(values) if n > 1 else 0.0
    s = sorted(values)
    p95 = s[min(n - 1, max(0, int(0.95 * n + 0.999999) - 1))]
    return {
        "n": n,
        "mean": mean,
        "median": statistics.median(values),
        "std": std,
        "min": min(values),
        "max": max(values),
        "p95": p95,
    }


def make_payload(seed: int, size: int) -> bytes:
    """Deterministic synthetic EHR record bytes of a fixed size."""
    chunk = (
        f"PATIENT_{seed:05d},synthetic_ehr,diagnosis=hypertension,"
        f"medication=amlodipine,notes="
    ).encode("utf-8")
    repeats = size // len(chunk) + 1
    return (chunk * repeats)[:size]


# ---------------------------------------------------------------------------
# Experiment 1: Crypto-only concurrency scaling
# ---------------------------------------------------------------------------
def crypto_transfer(sender_index: int, transfer_index: int, recipient_keys):
    payload = make_payload(sender_index * 1000 + transfer_index, PAYLOAD_SIZE)
    t0 = time.perf_counter_ns()

    t = time.perf_counter_ns()
    aes_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    ciphertext = AESGCM(aes_key).encrypt(nonce, payload, None)
    t_enc = time.perf_counter_ns() - t

    t = time.perf_counter_ns()
    digest = hashlib.sha256(ciphertext).hexdigest()
    t_hash = time.perf_counter_ns() - t

    t = time.perf_counter_ns()
    package = hybrid_wrap_key(
        recipient_keys.ecc_public, recipient_keys.mlkem_public, aes_key
    )
    t_wrap = time.perf_counter_ns() - t

    t = time.perf_counter_ns()
    assert hashlib.sha256(ciphertext).hexdigest() == digest
    t_verify = time.perf_counter_ns() - t

    t = time.perf_counter_ns()
    recovered_key = hybrid_unwrap_key(recipient_keys, package)
    t_unwrap = time.perf_counter_ns() - t

    t = time.perf_counter_ns()
    recovered = AESGCM(recovered_key).decrypt(nonce, ciphertext, None)
    t_dec = time.perf_counter_ns() - t
    assert recovered == payload

    t_total = time.perf_counter_ns() - t0
    return {
        "stage_encrypt_ms": t_enc / 1e6,
        "stage_hash_ms": t_hash / 1e6,
        "stage_wrap_ms": t_wrap / 1e6,
        "stage_verify_ms": t_verify / 1e6,
        "stage_unwrap_ms": t_unwrap / 1e6,
        "stage_decrypt_ms": t_dec / 1e6,
        "total_ms": t_total / 1e6,
    }


_BARRIER = None


def _init_barrier(barrier):
    global _BARRIER
    _BARRIER = barrier


def _crypto_hospital_process(args):
    """Run one simulated hospital node in its own OS process."""
    hospital_index, hospital_keys_bytes, hospitals, transfers = args
    hospital_keys = [keypair_from_bytes(k) for k in hospital_keys_bytes]
    # Wait until all simulated hospital processes are ready, then start together.
    if _BARRIER is not None:
        _BARRIER.wait()
    results = []
    for j in range(transfers):
        recipient_index = (hospital_index + 1 + j) % hospitals
        start_ns = time.time_ns()
        res = crypto_transfer(hospital_index, j, hospital_keys[recipient_index])
        end_ns = time.time_ns()
        res["hospital"] = hospital_index
        res["recipient_hospital"] = recipient_index
        res["transfer"] = j
        res["start_time_ns"] = start_ns
        res["end_time_ns"] = end_ns
        results.append(res)
    return results


def run_crypto_only():
    rows = []
    print("\n=== Experiment 1: crypto-only multi-hospital concurrency scaling ===")
    print(f"Logical CPUs available: {os.cpu_count()}")
    for hospitals in [2, 4, 8, 16]:
        hospital_keys = [generate_recipient_keypair() for _ in range(hospitals)]
        keys_bytes = [keypair_to_bytes(k) for k in hospital_keys]
        tasks = [
            (h, keys_bytes, hospitals, TRANSFERS_PER_HOSPITAL)
            for h in range(hospitals)
        ]
        ctx = mp.get_context("spawn")
        barrier = ctx.Barrier(hospitals + 1)
        with ctx.Pool(
            processes=hospitals,
            initializer=_init_barrier,
            initargs=(barrier,),
        ) as pool:
            async_result = pool.map_async(_crypto_hospital_process, tasks)
            barrier.wait()
            batches = async_result.get()
        results = [r for batch in batches for r in batch]
        wall = (max(r["end_time_ns"] for r in results) - min(r["start_time_ns"] for r in results)) / 1e9
        wall = max(wall, 1e-9)
        total_transfers = hospitals * TRANSFERS_PER_HOSPITAL
        latencies = [r["total_ms"] for r in results]
        stats = summarize(latencies)
        row = {
            "hospitals": hospitals,
            "concurrency": min(hospitals, 16),
            "transfers_per_hospital": TRANSFERS_PER_HOSPITAL,
            "total_transfers": total_transfers,
            "wall_time_s": wall,
            "throughput_transfers_per_s": total_transfers / wall,
            "e2e_mean_ms": stats["mean"],
            "e2e_median_ms": stats["median"],
            "e2e_std_ms": stats["std"],
            "e2e_p95_ms": stats["p95"],
            "stage_encrypt_mean_ms": statistics.fmean(
                r["stage_encrypt_ms"] for r in results
            ),
            "stage_hash_mean_ms": statistics.fmean(
                r["stage_hash_ms"] for r in results
            ),
            "stage_wrap_mean_ms": statistics.fmean(
                r["stage_wrap_ms"] for r in results
            ),
            "stage_unwrap_mean_ms": statistics.fmean(
                r["stage_unwrap_ms"] for r in results
            ),
            "stage_decrypt_mean_ms": statistics.fmean(
                r["stage_decrypt_ms"] for r in results
            ),
            "payload_bytes": PAYLOAD_SIZE,
        }
        rows.append(row)
        print(
            f"H={hospitals:<2} transfers={total_transfers:<4} "
            f"throughput={row['throughput_transfers_per_s']:.1f} tx/s "
            f"E2E mean={row['e2e_mean_ms']:.2f} ms "
            f"median={row['e2e_median_ms']:.2f} ms "
            f"std={row['e2e_std_ms']:.2f} ms"
        )
    return rows


# ---------------------------------------------------------------------------
# Experiment 2: Full on-chain multi-hospital workflow on local Hardhat
# ---------------------------------------------------------------------------
def deploy_contract(w3: Web3):
    artifact_path = (
        ROOT
        / "blockchain"
        / "artifacts"
        / "contracts"
        / "EHRStorage.sol"
        / "EHRStorage.json"
    )
    with open(artifact_path, "r", encoding="utf-8") as f:
        artifact = json.load(f)
    abi = artifact["abi"]
    bytecode = artifact["bytecode"]
    factory = w3.eth.contract(abi=abi, bytecode=bytecode)
    tx_hash = factory.constructor().transact({"from": w3.eth.accounts[0]})
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return w3.eth.contract(address=receipt.contractAddress, abi=abi), abi, bytecode


def onchain_transfer(
    w3: Web3,
    contract,
    sender_account: str,
    sender_keys,
    recipient_index: int,
    recipient_account: str,
    recipient_keys,
    patient_id: str,
    payload: bytes,
):
    t0 = time.perf_counter_ns()

    t = time.perf_counter_ns()
    aes_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    ciphertext = nonce + AESGCM(aes_key).encrypt(nonce, payload, None)
    t_enc = time.perf_counter_ns() - t

    t = time.perf_counter_ns()
    digest = hashlib.sha256(ciphertext).hexdigest()
    t_hash = time.perf_counter_ns() - t

    t = time.perf_counter_ns()
    package = hybrid_wrap_key(
        recipient_keys.ecc_public, recipient_keys.mlkem_public, aes_key
    )
    t_wrap = time.perf_counter_ns() - t

    # Off-chain storage write (local file); measured as a real filesystem op.
    t = time.perf_counter_ns()
    storage_dir = RESULTS_DIR / "sim_storage"
    storage_dir.mkdir(exist_ok=True)
    file_path = storage_dir / f"{patient_id}_{recipient_index}.bin"
    with open(file_path, "wb") as f:
        f.write(ciphertext)
    t_storage = time.perf_counter_ns() - t

    # On-chain registration + access grant to receiving hospital.
    t = time.perf_counter_ns()
    file_url = f"http://127.0.0.1:9000/files/{file_path.name}"
    tx1 = contract.functions.addRecord(
        patient_id, file_url, digest
    ).transact({"from": sender_account})
    receipt1 = w3.eth.wait_for_transaction_receipt(tx1)
    tx2 = contract.functions.grantAccess(
        patient_id, recipient_account
    ).transact({"from": sender_account})
    receipt2 = w3.eth.wait_for_transaction_receipt(tx2)
    t_chain_write = time.perf_counter_ns() - t

    # Receiving hospital queries blockchain metadata.
    t = time.perf_counter_ns()
    records = contract.functions.getRecords(patient_id).call(
        {"from": recipient_account}
    )
    t_chain_read = time.perf_counter_ns() - t
    latest = records[-1]
    stored_hash = latest[2]

    # Fetch off-chain ciphertext and verify integrity.
    t = time.perf_counter_ns()
    with open(file_path, "rb") as f:
        downloaded = f.read()
    computed = hashlib.sha256(downloaded).hexdigest()
    if computed != stored_hash:
        raise RuntimeError("Integrity verification failed")
    t_verify = time.perf_counter_ns() - t

    # Unwrap AES key using BOTH recipient private keys and decrypt.
    t = time.perf_counter_ns()
    recovered_key = hybrid_unwrap_key(recipient_keys, package)
    t_unwrap = time.perf_counter_ns() - t

    t = time.perf_counter_ns()
    decrypted = AESGCM(recovered_key).decrypt(
        downloaded[:12], downloaded[12:], None
    )
    t_dec = time.perf_counter_ns() - t
    if decrypted != payload:
        raise RuntimeError("Decryption mismatch")

    t_total = time.perf_counter_ns() - t0
    return {
        "stage_encrypt_ms": t_enc / 1e6,
        "stage_hash_ms": t_hash / 1e6,
        "stage_hybrid_wrap_ms": t_wrap / 1e6,
        "stage_storage_ms": t_storage / 1e6,
        "stage_chain_write_ms": t_chain_write / 1e6,
        "stage_chain_read_ms": t_chain_read / 1e6,
        "stage_verify_ms": t_verify / 1e6,
        "stage_hybrid_unwrap_ms": t_unwrap / 1e6,
        "stage_decrypt_ms": t_dec / 1e6,
        "total_ms": t_total / 1e6,
        "add_record_gas": receipt1.gasUsed,
        "grant_access_gas": receipt2.gasUsed,
        "gas_cost_eth": (
            (
                receipt1.gasUsed
                * getattr(receipt1, "effectiveGasPrice", getattr(receipt1, "gasPrice", 0))
                + receipt2.gasUsed
                * getattr(receipt2, "effectiveGasPrice", getattr(receipt2, "gasPrice", 0))
            )
            / 1e18
        ),
    }


def run_onchain_multi_hospital():
    print("\n=== Experiment 2: on-chain multi-hospital workflow (Hardhat) ===")
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    if not w3.is_connected():
        raise SystemExit("Hardhat node not reachable at " + RPC_URL)
    contract, _, _ = deploy_contract(w3)
    print(f"Deployed benchmark contract at {contract.address}")

    hospitals = [2, 4, 8]
    transfers_per_hospital = int(os.environ.get("ONCHAIN_TRANSFERS_PER_HOSPITAL", "5"))
    all_rows = []
    raw_rows = []

    for h_count in hospitals:
        accounts = w3.eth.accounts[:h_count]
        keys = [generate_recipient_keypair() for _ in range(h_count)]
        results = []
        lock = threading.Lock()
        barrier = threading.Barrier(h_count)

        def worker(h: int):
            local = []
            barrier.wait()
            for j in range(transfers_per_hospital):
                recipient_index = (h + 1 + j) % h_count
                patient_id = f"MH_{h_count}_{h}_{j}"
                payload = make_payload(
                    h * 10000 + j * 100 + h_count, PAYLOAD_SIZE
                )
                res = onchain_transfer(
                    w3,
                    contract,
                    accounts[h],
                    keys[h],
                    recipient_index,
                    accounts[recipient_index],
                    keys[recipient_index],
                    patient_id,
                    payload,
                )
                res["sender_hospital"] = h
                res["recipient_hospital"] = recipient_index
                res["patient_id"] = patient_id
                res["hospitals"] = h_count
                local.append(res)
            with lock:
                results.extend(local)

        t0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=h_count) as ex:
            list(ex.map(worker, range(h_count)))
        wall = time.perf_counter() - t0
        total = h_count * transfers_per_hospital
        lat = summarize([r["total_ms"] for r in results])
        chain_w = summarize([r["stage_chain_write_ms"] for r in results])
        chain_r = summarize([r["stage_chain_read_ms"] for r in results])
        gas_mean = statistics.fmean(
            r["add_record_gas"] + r["grant_access_gas"] for r in results
        )
        cost_mean = statistics.fmean(r["gas_cost_eth"] for r in results)
        row = {
            "hospitals": h_count,
            "transfers_per_hospital": transfers_per_hospital,
            "total_transfers": total,
            "wall_time_s": wall,
            "throughput_transfers_per_s": total / wall,
            "e2e_mean_ms": lat["mean"],
            "e2e_median_ms": lat["median"],
            "e2e_std_ms": lat["std"],
            "e2e_p95_ms": lat["p95"],
            "chain_write_mean_ms": chain_w["mean"],
            "chain_read_mean_ms": chain_r["mean"],
            "crypto_encrypt_mean_ms": statistics.fmean(
                r["stage_encrypt_ms"] for r in results
            ),
            "crypto_wrap_mean_ms": statistics.fmean(
                r["stage_hybrid_wrap_ms"] for r in results
            ),
            "crypto_unwrap_mean_ms": statistics.fmean(
                r["stage_hybrid_unwrap_ms"] for r in results
            ),
            "crypto_decrypt_mean_ms": statistics.fmean(
                r["stage_decrypt_ms"] for r in results
            ),
            "storage_write_mean_ms": statistics.fmean(
                r["stage_storage_ms"] for r in results
            ),
            "mean_gas_per_transfer": gas_mean,
            "mean_gas_cost_eth_per_transfer": cost_mean,
            "payload_bytes": PAYLOAD_SIZE,
        }
        all_rows.append(row)
        for r in results:
            raw_rows.append({**r})
        print(
            f"H={h_count}: transfers={total} throughput={row['throughput_transfers_per_s']:.2f} tx/s "
            f"E2E mean={row['e2e_mean_ms']:.1f} ms median={row['e2e_median_ms']:.1f} "
            f"std={row['e2e_std_ms']:.1f} ms chain_write={row['chain_write_mean_ms']:.1f} ms "
            f"gas/transfer={gas_mean:.1f}"
        )

    return all_rows, raw_rows


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    crypto_rows = run_crypto_only()
    write_csv(RESULTS_DIR / "multi_hospital_crypto_results.csv", crypto_rows)

    onchain_rows, onchain_raw = run_onchain_multi_hospital()
    write_csv(RESULTS_DIR / "multi_hospital_onchain_results.csv", onchain_rows)
    write_csv(RESULTS_DIR / "multi_hospital_onchain_raw.csv", onchain_raw)

    with open(RESULTS_DIR / "multi_hospital_results.json", "w", encoding="utf-8") as f:
        json.dump(
            {"crypto_only": crypto_rows, "onchain": onchain_rows},
            f,
            indent=2,
        )
    print("\nSaved multi-hospital results to", RESULTS_DIR)


if __name__ == "__main__":
    main()
