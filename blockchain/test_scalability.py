import os
import json
import time
import hashlib
import csv
from cryptography.fernet import Fernet
from web3 import Web3

RPC_URL = "http://127.0.0.1:8545"
w3 = Web3(Web3.HTTPProvider(RPC_URL))

CONTRACT_ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE_DIR)
ABI_PATH = os.path.join(BASE_DIR, "artifacts", "contracts", "EHRStorage.sol", "EHRStorage.json")
EHR_CSV_PATH = os.path.join(ROOT, "ehr", "data", "EHR.csv")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

with open(ABI_PATH, "r") as f:
    contract_abi = json.load(f)["abi"]

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=contract_abi)

SENDER_ACCOUNT = w3.eth.accounts[0]
DOCTOR_ACCOUNT = w3.eth.accounts[1]

KEY = Fernet.generate_key()
cipher = Fernet(KEY)

BATCH_SIZES = [10, 100, 500, 1000]

def load_csv_data(limit):
    rows = []
    with open(EHR_CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if i >= limit:
                break
            rows.append(row)
    return rows

def run_scalability_test():
    print("[+] Starting Blockchain Scalability Test (Pure Standard Library)...")
    results = []

    for size in BATCH_SIZES:
        print(f"\n==================================================")
        print(f" TESTING BATCH SIZE: {size} RECORDS ")
        print(f"==================================================")

        sample_rows = load_csv_data(size)

        total_tx_time = 0
        total_gas_used = 0
        total_query_time = 0

        # Pre-generate encrypted data
        records_to_process = []
        for idx, row in enumerate(sample_rows):
            p_id = str(row.get("uniquepid", idx)) + f"_{idx}"
            raw_json = json.dumps(row)
            enc_data = cipher.encrypt(raw_json.encode())
            file_hash = hashlib.sha256(enc_data).hexdigest()
            file_url = f"http://127.0.0.1:9000/files/{p_id}.bin"
            records_to_process.append((p_id, file_url, file_hash))

        # 1. Transaction & Gas Measurement
        print(f"  • Registering {size} records on blockchain...")
        tx_start = time.time()
        
        for p_id, file_url, file_hash in records_to_process:
            tx_hash = contract.functions.addRecord(p_id, file_url, file_hash).transact({'from': SENDER_ACCOUNT})
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
            total_gas_used += receipt.gasUsed

            grant_tx = contract.functions.grantAccess(p_id, DOCTOR_ACCOUNT).transact({'from': SENDER_ACCOUNT})
            w3.eth.wait_for_transaction_receipt(grant_tx)

        tx_end = time.time()
        total_tx_time = (tx_end - tx_start) * 1000 # in ms

        # 2. Query Measurement
        print(f"  • Querying {size} records from blockchain...")
        query_start = time.time()

        for p_id, _, _ in records_to_process:
            _ = contract.functions.getRecords(p_id).call({'from': DOCTOR_ACCOUNT})

        query_end = time.time()
        total_query_time = (query_end - query_start) * 1000 # in ms

        avg_tx_time = total_tx_time / size
        avg_gas = total_gas_used / size
        avg_query_time = total_query_time / size

        res = {
            "Batch Size": size,
            "Total Tx Time (ms)": round(total_tx_time, 2),
            "Avg Tx Time/Rec (ms)": round(avg_tx_time, 2),
            "Total Gas Used": total_gas_used,
            "Avg Gas/Rec": round(avg_gas, 2),
            "Total Query Time (ms)": round(total_query_time, 2),
            "Avg Query Time/Rec (ms)": round(avg_query_time, 2)
        }
        results.append(res)

    # Save Results to CSV
    output_csv = os.path.join(RESULTS_DIR, "scalability_results.csv")
    fieldnames = list(results[0].keys())
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Output Summary Table
    print("\n\n==========================================================================================")
    print(" SCALABILITY TEST RESULTS SUMMARY ")
    print("==========================================================================================")
    header = f"{'Batch Size':<12} | {'Total Tx (ms)':<15} | {'Avg Tx (ms)':<13} | {'Total Gas':<12} | {'Avg Gas':<10} | {'Total Query (ms)':<17} | {'Avg Query (ms)':<15}"
    print(header)
    print("-" * len(header))
    for r in results:
        print(f"{r['Batch Size']:<12} | {r['Total Tx Time (ms)']:<15} | {r['Avg Tx Time/Rec (ms)']:<13} | {r['Total Gas Used']:<12} | {r['Avg Gas/Rec']:<10} | {r['Total Query Time (ms)']:<17} | {r['Avg Query Time/Rec (ms)']:<15}")
    print("==========================================================================================")
    print(f"\n[+] Scalability results saved directly to '{output_csv}'")

if __name__ == "__main__":
    run_scalability_test()