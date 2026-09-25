import json
import os
from web3 import Web3

# 1. Connect to Local Hardhat Node
RPC_URL = "http://127.0.0.1:8545"
w3 = Web3(Web3.HTTPProvider(RPC_URL))

if not w3.is_connected():
    print("[-] Error: Cannot connect to Hardhat Local Node!")
    exit()

print("[+] Connected to Hardhat Local Blockchain!")

# 2. Deployed Contract Details
CONTRACT_ADDRESS = "0xDc64a140Aa3E981100a9becA4E685f962f0cF6C9"

# Load Contract ABI from Hardhat Artifacts
ABI_PATH = os.path.join("blockchain", "artifacts", "contracts", "EHRStorage.sol", "EHRStorage.json")

with open(ABI_PATH, "r") as f:
    contract_json = json.load(f)
    contract_abi = contract_json["abi"]

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=contract_abi)

# 3. Test Register Record Function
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