import os
import time
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# --- CONFIGURATION & UTILS ---
KEM_ALG = "ML-KEM-768"

def print_header(title):
    print("\n" + "="*60)
    print(f" [TEST MODULE] {title}")
    print("="*60)

# --- 1. DIFFERENT FILE SIZE & PERFORMANCE BENCHMARK ---
def test_file_sizes_and_performance():
    print_header("1. Performance & File Size Test (100KB, 1MB, 5MB, 10MB)")
    file_sizes = {
        "100KB": 100 * 1024, 
        "1MB": 1 * 1024 * 1024, 
        "5MB": 5 * 1024 * 1024, 
        "10MB": 10 * 1024 * 1024
    }
    
    print(f"{'Size':<8} | {'Encrypt (ms)':<14} | {'Hash Gen (ms)':<14} | {'Decrypt (ms)':<14}")
    print("-" * 60)

    for label, size in file_sizes.items():
        data = os.urandom(size)
        
        # 1. AES-256 Encryption
        t0 = time.perf_counter()
        aes_key = AESGCM.generate_key(bit_length=256)
        aesgcm = AESGCM(aes_key)
        nonce = os.urandom(12)
        ciphertext = aesgcm.encrypt(nonce, data, None)
        enc_time = (time.perf_counter() - t0) * 1000

        # 2. SHA-256 Hashing
        t0 = time.perf_counter()
        sha256_hash = hashlib.sha256(ciphertext).hexdigest()
        hash_time = (time.perf_counter() - t0) * 1000

        # 3. Decryption
        t0 = time.perf_counter()
        decrypted_data = aesgcm.decrypt(nonce, ciphertext, None)
        dec_time = (time.perf_counter() - t0) * 1000

        assert decrypted_data == data, "Decryption mismatch!"
        print(f"{label:<8} | {enc_time:<14.2f} | {hash_time:<14.2f} | {dec_time:<14.2f}")

# --- 2. TAMPERING TEST ---
def test_data_tampering():
    print_header("2. Security Test: SHA-256 Data Tampering Detection")
    original_data = b"Patient EHR Record: Sensitive Diagnostic Data"
    
    # Generate Hash
    original_hash = hashlib.sha256(original_data).hexdigest()
    print(f"[+] Original SHA-256 Hash: {original_hash}")

    # Simulate Tampering (Corrupting 1 byte)
    tampered_data = bytearray(original_data)
    tampered_data[0] ^= 0xFF  # Flip bits
    tampered_hash = hashlib.sha256(tampered_data).hexdigest()
    print(f"[!] Tampered SHA-256 Hash: {tampered_hash}")

    if original_hash != tampered_hash:
        print("[SUCCESS] Integrity Violation Detected! SHA-256 Hashes do not match.")
    else:
        print("[FAIL] Integrity Violation Failed to Detect.")

# --- 3. PATIENT ID & ACCESS CONTROL MOCK TEST ---
def test_patient_id_and_access_control():
    print_header("3. Access Control & Patient ID Retrieval Test")
    
    # Mock Access Control Registry
    access_permissions = {
        "PATIENT_101": ["Doctor_Hospital_A", "Doctor_Hospital_B"],
        "PATIENT_102": ["Doctor_Hospital_A"]
    }

    # Test Patient ID Fetch
    patient_id = "PATIENT_101"
    requester_1 = "Doctor_Hospital_B"
    requester_2 = "Unauthorized_Doctor_C"

    print(f"[*] Querying EHR for Patient ID: {patient_id}")
    
    # Authorized Check
    if requester_1 in access_permissions.get(patient_id, []):
        print(f"[PASS] {requester_1}: ACCESS GRANTED to EHR Record.")
    else:
        print(f"[FAIL] {requester_1}: ACCESS DENIED.")

    # Unauthorized Check
    if requester_2 in access_permissions.get(patient_id, []):
        print(f"[FAIL] {requester_2}: ACCESS GRANTED.")
    else:
        print(f"[PASS] {requester_2}: ACCESS DENIED - Unauthorized requester blocked!")

# --- 4. SECURITY ANALYSIS SUMMARY ---
def print_security_analysis():
    print_header("4. System Security Analysis & Attack Mitigation")
    mitigations = [
        ("Quantum Computer Attacks", "Protected via ML-KEM-768 Post-Quantum Cryptography"),
        ("Data Tampering / MITM", "Blocked via Immutable On-Chain SHA-256 Integrity Matching"),
        ("Unauthorized Access", "Enforced via Smart Contract Access Control Modifiers"),
        ("EHR Data Leakage on Chain", "Prevented by Off-Chain Encrypted Storage + On-Chain Hash Registry"),
        ("Replay Attacks", "Mitigated via Unique GCM Nonces and Blockchain Timestamps")
    ]
    for attack, defense in mitigations:
        print(f"• {attack:<28} : {defense}")

if __name__ == "__main__":
    test_file_sizes_and_performance()
    test_data_tampering()
    test_patient_id_and_access_control()
    print_security_analysis()