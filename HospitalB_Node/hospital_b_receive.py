import hashlib
import json
import os
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from web3 import Web3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE_DIR)
sys.path.insert(0, os.path.join(ROOT, "crypto"))

from hybrid_kem import (  # noqa: E402
    generate_recipient_keypair,
    hybrid_unwrap_key,
    hybrid_wrap_key,
)

RPC_URL = "http://127.0.0.1:8545"
w3 = Web3(Web3.HTTPProvider(RPC_URL))
if not w3.is_connected():
    raise SystemExit("[-] Error: Hardhat Local Node is not running!")

CONTRACT_ADDRESS = w3.to_checksum_address(
    os.environ.get("EHR_CONTRACT_ADDRESS", "0x5FbDB2315678afecb367f032d93F642f64180aa3")
)
with open(os.path.join(ROOT, "blockchain", "EHRStorage_ABI.json"), "r") as f:
    contract_abi = json.load(f)
contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=contract_abi)
deployer_account = w3.eth.accounts[0]


def main() -> None:
    print("\n=================== HOSPITAL A (SENDER) ===================")
    patient_id = "PATIENT_202"
    original_ehr_data = (
        "PATIENT MEDICAL REPORT: Diagnosis = Healthy, Blood Type = A+, "
        "Prescriptions = Paracetamol"
    )
    print(f"[+] Original EHR Content from Hospital A:\n    --> '{original_ehr_data}'")

    # Hospital B publishes its hybrid recipient public keys (ECC P-256 + ML-KEM-768).
    hospital_b_keys = generate_recipient_keypair()

    # Hospital A generates the AES-256-GCM content key and encrypts the EHR.
    aes_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    encrypted_file_bytes = AESGCM(aes_key).encrypt(
        nonce, original_ehr_data.encode("utf-8"), None
    )
    encrypted_filename = "hospital_a_to_b_encrypted.bin"
    encrypted_path = os.path.join(BASE_DIR, encrypted_filename)
    with open(encrypted_path, "wb") as f:
        # Prepend the content nonce so Hospital B can decrypt the file payload.
        f.write(nonce + encrypted_file_bytes)

    # Hospital A wraps the AES key with the hybrid ECC + ML-KEM-768 KEM.
    hybrid_package = hybrid_wrap_key(
        hospital_b_keys.ecc_public,
        hospital_b_keys.mlkem_public,
        aes_key,
    )

    file_hash = hashlib.sha256(nonce + encrypted_file_bytes).hexdigest()
    file_url = f"http://127.0.0.1:9000/files/{encrypted_filename}"

    print("[+] EHR Encrypted using AES-256-GCM; key wrapped with hybrid ECC + ML-KEM-768")
    print(f"[+] Off-chain Storage Reference: {file_url}")
    print(f"[+] Computed SHA-256 Hash: {file_hash}")

    tx_hash = contract.functions.addRecord(
        patient_id, file_url, file_hash
    ).transact({"from": deployer_account})
    w3.eth.wait_for_transaction_receipt(tx_hash)
    print(f"[+] Successfully Registered Record on Blockchain! Tx: {tx_hash.hex()}")

    print("\n=================== HOSPITAL B (RECEIVER) ===================")
    records = contract.functions.getRecords(patient_id).call(
        {"from": deployer_account}
    )
    latest_record = records[-1]
    retrieved_url = latest_record[1]
    stored_hash = latest_record[2]
    print(f"[+] Blockchain Record Verified!\n    - File Reference: {retrieved_url}")
    print(f"    - Stored Hash: {stored_hash}")

    with open(encrypted_path, "rb") as f:
        downloaded_bytes = f.read()
    downloaded_hash = hashlib.sha256(downloaded_bytes).hexdigest()
    print(f"[+] Computed Hash of Downloaded File: {downloaded_hash}")
    if downloaded_hash != stored_hash:
        raise SystemExit("[-] INTEGRITY CHECK FAILED: File has been tampered!")
    print("[+] INTEGRITY CHECK PASSED: Downloaded file matches Blockchain Hash!")

    # Hospital B unwraps AES key using BOTH its ECC and ML-KEM private keys.
    recovered_aes_key = hybrid_unwrap_key(hospital_b_keys, hybrid_package)
    downloaded_nonce = downloaded_bytes[:12]
    downloaded_ct = downloaded_bytes[12:]
    decrypted_data = AESGCM(recovered_aes_key).decrypt(
        downloaded_nonce, downloaded_ct, None
    ).decode("utf-8")

    print("\n=================== DECRYPTION SUCCESSFUL ===================")
    print("[+] Hospital B decrypted the medical record:")
    print(f"    --> '{decrypted_data}'")
    print("=================================================================\n")


if __name__ == "__main__":
    main()
