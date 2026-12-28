import json
import os
from pathlib import Path

from web3 import Web3

BASE_DIR = Path(__file__).resolve().parent
RPC_URL = "http://127.0.0.1:8545"
w3 = Web3(Web3.HTTPProvider(RPC_URL))

if not w3.is_connected():
    print("[-] Error: Cannot connect to Hardhat Local Node!")
    exit()

print("[+] Connected to Hardhat Local Blockchain!")

CONTRACT_ADDRESS = w3.to_checksum_address(
    os.environ.get("EHR_CONTRACT_ADDRESS", "0x5FbDB2315678afecb367f032d93F642f64180aa3")
)

ABI_PATH = BASE_DIR / "EHRStorage_ABI.json"

with open(ABI_PATH, "r") as f:
    contract_abi = json.load(f)

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=contract_abi)

def register_ehr_on_chain(patient_id, file_url, sha256_hash):
    # Using Account #0 from Hardhat node
    account = w3.eth.accounts[0]
    
    print(f"\n[+] Registering EHR for Patient: {patient_id}")
    print(f"[+] File URL: {file_url}")
    print(f"[+] Hash: {sha256_hash}")
    
    tx_hash = contract.functions.addRecord(
        patient_id,
        file_url,
        sha256_hash
    ).transact({'from': account})
    
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    print(f"[+] Transaction Successful!")
    print(f"[+] Tx Hash: {tx_receipt.transactionHash.hex()}")
    print(f"[+] Block Number: {tx_receipt.blockNumber}")

if __name__ == "__main__":
    # Test Data
    sample_patient = "PATIENT_101"
    sample_url = "http://127.0.0.1:9000/download/encrypted_EHR.bin"
    sample_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    register_ehr_on_chain(sample_patient, sample_url, sample_hash)