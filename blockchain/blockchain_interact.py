import json
import hashlib
from pathlib import Path

from web3 import Web3

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent

w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:8545"))

if not w3.is_connected():
    print("[-] Failed to connect to Blockchain node! Make sure 'npx hardhat node' is running.")
    exit()

print("[+] Connected to Local Blockchain Node!")

contract_address = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
deployer_private_key = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
deployer_account = w3.eth.account.from_key(deployer_private_key).address

with open(BASE_DIR / "EHRStorage_ABI.json", "r") as f:
    abi = json.load(f)

contract = w3.eth.contract(address=contract_address, abi=abi)

def get_file_hash(filepath):
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(8192):
            sha256.update(chunk)
    return sha256.hexdigest()

encrypted_file_path = ROOT / "ehr" / "data" / "encrypted_EHR.bin"
file_hash = get_file_hash(encrypted_file_path)

patient_id = "PATIENT_101"
file_reference = "ehr/data/encrypted_EHR.bin"

print("[+] Sending transaction to Blockchain via addRecord()...")
tx = contract.functions.addRecord(patient_id, file_reference, file_hash).build_transaction({
    'from': deployer_account,
    'nonce': w3.eth.get_transaction_count(deployer_account),
    'gas': 3000000,
    'gasPrice': w3.eth.gas_price
})

signed_tx = w3.eth.account.sign_transaction(tx, private_key=deployer_private_key)
tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

print(f"[+] Record Stored Successfully! Tx Hash: {tx_hash.hex()}")

# Retrieve Record
records = contract.functions.getRecords(patient_id).call({'from': deployer_account})

print("\n==============================================")
print(f"[+] Retrieved Metadata for {patient_id} from Blockchain:")
for idx, rec in enumerate(records):
    print(f"  Record #{idx+1}:")
    # Mapping based on contract struct output: [fileReference, fileHash] or tuple order
    if len(rec) >= 3:
        print(f"    - Patient ID    : {rec[0]}")
        print(f"    - File Reference: {rec[1]}")
        print(f"    - SHA-256 Hash  : {rec[2]}")
    elif len(rec) == 2:
        print(f"    - File Reference: {rec[0]}")
        print(f"    - SHA-256 Hash  : {rec[1]}")
print("==============================================\n")