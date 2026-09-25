import base64
import json
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

# =====================================================================
# 1. CRYPTOGRAPHIC KEY LOADERS
# =====================================================================

def load_aes_key(file_path="aes_key.txt"):
    """
    Load AES-256 Key from a Base64-encoded text file.
    """
    with open(file_path, "r") as f:
        b64_str = f.read().strip()
    return base64.b64decode(b64_str)

def load_ecc_private_key(file_path="ecc_private_key.pem"):
    """
    Load ECC Private Key from a PEM formatted file.
    """
    with open(file_path, "rb") as f:
        private_key = serialization.load_pem_private_key(
            f.read(),
            password=None
        )
    return private_key

def load_ecc_public_key(file_path="ecc_public_key.pem"):
    """
    Load ECC Public Key from a PEM formatted file.
    """
    with open(file_path, "rb") as f:
        public_key = serialization.load_pem_public_key(f.read())
    return public_key

def load_binary_file(file_path):
    """
    Generic utility function to read raw binary files (ML-KEM & Encrypted EHR).
    """
    with open(file_path, "rb") as f:
        return f.read()

# =====================================================================
# 2. DECRYPTION ENGINE
# =====================================================================

def decrypt_ehr(aes_key, encrypted_file_path="encrypted_EHR.bin"):
    """
    Decrypts encrypted_EHR.bin using AES-256-GCM.
    Extracts the initial 12-byte Nonce and decrypts the remaining Ciphertext payload.
    """
    encrypted_data = load_binary_file(encrypted_file_path)
    
    # Extract 12-byte Nonce (Initialization Vector) and Ciphertext
    nonce = encrypted_data[:12]
    ciphertext = encrypted_data[12:]
    
    # Initialize AES-GCM cipher with the loaded key
    aesgcm = AESGCM(aes_key)
    decrypted_bytes = aesgcm.decrypt(nonce, ciphertext, None)
    
    return decrypted_bytes.decode("utf-8")

# =====================================================================
# 3. MAIN PIPELINE EXECUTION
# =====================================================================

if __name__ == "__main__":
    print("=" * 65)
    print("[+] INITIALIZING CRYPTOGRAPHIC ASSETS LOADERS...")
    print("=" * 65)

    try:
        # 1. Load AES Key from Base64 file
        aes_key = load_aes_key("aes_key.txt")
        print(f"[✓] AES Key Loaded Successfully (Key Size: {len(aes_key) * 8}-bit)")

        # 2. Load Elliptic Curve Cryptography (ECC) Keys from PEM files
        ecc_priv = load_ecc_private_key("ecc_private_key.pem")
        ecc_pub = load_ecc_public_key("ecc_public_key.pem")
        print(f"[✓] ECC Keypair Loaded Successfully (Curve: {ecc_priv.curve.name})")

        # 3. Load Post-Quantum ML-KEM / Kyber Binary Assets
        mlkem_priv = load_binary_file("mlkem_private_key.bin")
        mlkem_pub = load_binary_file("mlkem_public_key.bin")
        mlkem_ct = load_binary_file("mlkem_ciphertext.bin")
        mlkem_protected_aes = load_binary_file("mlkem_protected_aes_key.bin")
        print(f"[✓] ML-KEM (Kyber) Post-Quantum Assets Loaded Successfully")

        # 4. Decrypt the Encrypted Electronic Health Record (EHR)
        print("\n" + "=" * 65)
        print("[+] DECRYPTING 'encrypted_EHR.bin' USING LOADED AES-256 KEY...")
        print("=" * 65)

        decrypted_str = decrypt_ehr(aes_key, "encrypted_EHR.bin")

        print("\n[SUCCESS] DECRYPTED EHR RECORD CONTENT:")
        try:
            # Parse as JSON if formatted as JSON
            patient_data = json.loads(decrypted_str)
            print(json.dumps(patient_data, indent=2))
        except json.JSONDecodeError:
            # Fallback to direct raw output (e.g. CSV / Plaintext format)
            print(decrypted_str)

    except FileNotFoundError as e:
        print(f"\n[-] ERROR: Missing target asset file! Path: {e.filename}")
    except Exception as e:
        print(f"\n[-] DECRYPTION FAILED: {str(e)}")