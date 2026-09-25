import os
import json
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import mlkem
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from web3 import Web3

# 1. SETUP BLOCKCHAIN CONNECTION
RPC_URL = "http://127.0.0.1:8545"
w3 = Web3(Web3.HTTPProvider(RPC_URL))

if not w3.is_connected():
    print("[-] Error: Hardhat Local Node is not running!")
    exit()

CONTRACT_ADDRESS = "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512"

with open("EHRStorage_ABI.json", "r") as f:
    contract_abi = json.load(f)

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=contract_abi)
deployer_account = w3.eth.accounts[0]

# ============================================================
# STEP 1: HOSPITAL A ENCRYPTS & SENDS EHR
# ============================================================
print("\n=================== 🏥 HOSPITAL A (SENDER) ===================")
patient_id = "PATIENT_202"
original_ehr_data = "PATIENT MEDICAL REPORT: Diagnosis = Healthy, Blood Type = A+, Prescriptions = Paracetamol"
print(f"[+] Original EHR Content from Hospital A:\n    --> '{original_ehr_data}'")

# Generate Keys
aes_key = AESGCM.generate_key(bit_length=256)
mlkem_private = mlkem.MLKEM768PrivateKey.generate()
mlkem_public = mlkem_private.public_key()

# Encrypt File with AES-GCM
aesgcm = AESGCM(aes_key)
nonce = os.urandom(12)
encrypted_file_bytes = aesgcm.encrypt(nonce, original_ehr_data.encode('utf-8'), None)

# Save Encrypted File
encrypted_filename = "hospital_a_to_b_encrypted.bin"
with open(encrypted_filename, "wb") as f:
    f.write(encrypted_file_bytes)

# Encapsulate AES Key with Post-Quantum ML-KEM
shared_secret, mlkem_ciphertext = mlkem_public.encapsulate()
wrapping_key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"ML-KEM AES-256 key protection").derive(shared_secret)
key_nonce = os.urandom(12)
protected_aes_key = AESGCM(wrapping_key).encrypt(key_nonce, aes_key, None)

# Compute Hash for Blockchain Verification
file_hash = hashlib.sha256(encrypted_file_bytes).hexdigest()
file_url = f"http://127.0.0.1:9000/files/{encrypted_filename}"

print(f"[+] EHR Encrypted using AES-256-GCM + ML-KEM-768")
print(f"[+] Off-chain Storage Reference: {file_url}")
print(f"[+] Computed SHA-256 Hash: {file_hash}")

# Store Metadata on Smart Contract
tx_hash = contract.functions.addRecord(patient_id, file_url, file_hash).transact({'from': deployer_account})
w3.eth.wait_for_transaction_receipt(tx_hash)
print(f"[+] Successfully Registered Record on Blockchain! Tx: {tx_hash.hex()}")

# ============================================================
# STEP 2: HOSPITAL B FETCHES, VERIFIES & DECRYPTS
# ============================================================
print("\n=================== 🏥 HOSPITAL B (RECEIVER) ===================")
print(f"[+] Hospital B requesting EHR Records for {patient_id} from Blockchain...")

records = contract.functions.getRecords(patient_id).call({'from': deployer_account})
latest_record = records[-1] if isinstance(records, list) and len(records) > 0 else records

# Robust field mapping depending on tuple length (Struct: [patientId, fileReference, fileHash] or [fileReference, fileHash])
if len(latest_record) >= 3:
    retrieved_patient_id = latest_record[0]
    retrieved_url = latest_record[1]
    stored_hash = latest_record[2]
elif len(latest_record) == 2:
    retrieved_url = latest_record[0]
    stored_hash = latest_record[1]

print(f"[+] Blockchain Record Verified!")
print(f"    - File Reference: {retrieved_url}")
print(f"    - Stored Hash: {stored_hash}")

# Read Local Encrypted File (Simulating Off-chain Download)
with open(encrypted_filename, "rb") as f:
    downloaded_bytes = f.read()

# Integrity Verification
downloaded_hash = hashlib.sha256(downloaded_bytes).hexdigest()
print(f"[+] Computed Hash of Downloaded File: {downloaded_hash}")

if downloaded_hash == stored_hash:
    print("[+] INTEGRITY CHECK PASSED: Downloaded file matches Blockchain Hash perfectly!")
else:
    print("[-] INTEGRITY CHECK FAILED: File has been tampered!")
    exit()

# Decrypt AES Key using ML-KEM Private Key
rec_secret = mlkem_private.decapsulate(mlkem_ciphertext)
rec_wrapping_key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"ML-KEM AES-256 key protection").derive(rec_secret)
recovered_aes_key = AESGCM(rec_wrapping_key).decrypt(key_nonce, protected_aes_key, None)

# Decrypt EHR Content
decrypted_bytes = AESGCM(recovered_aes_key).decrypt(nonce, downloaded_bytes, None)
decrypted_data = decrypted_bytes.decode('utf-8')

print("\n=================== 🎉 DECRYPTION SUCCESSFUL ===================")
print(f"[+] Hospital B decrypted the medical record:")
print(f"    --> '{decrypted_data}'")
print("=================================================================\n")