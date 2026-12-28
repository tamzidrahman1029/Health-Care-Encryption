import os
import sys
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
KEYS_DIR = BASE_DIR / "keys"
EHR_DATA_DIR = ROOT / "ehr" / "data"
EHR_OUTPUT_DIR = ROOT / "ehr" / "decrypted"
EHR_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BASE_DIR))

from hybrid_kem import hybrid_unwrap_key, load_recipient_keys


def main() -> None:
    # 1. Load recipient hybrid private keys (ECC P-256 + ML-KEM-768)
    keypair = load_recipient_keys(prefix=str(KEYS_DIR) + os.sep)

    # 2. Load hybrid protected package and recover the AES key
    with open(KEYS_DIR / "hybrid_protected_aes_key.bin", "rb") as f:
        package = f.read()
    aes_key = hybrid_unwrap_key(keypair, package)
    print("AES key recovered successfully via hybrid ECC + ML-KEM!")

    # 3. Read encrypted EHR file
    with open(EHR_DATA_DIR / "encrypted_EHR.bin", "rb") as f:
        encrypted_ehr_data = f.read()

    # 4. Split 12-byte nonce and ciphertext
    ehr_nonce = encrypted_ehr_data[:12]
    ciphertext = encrypted_ehr_data[12:]

    # 5. Decrypt EHR record
    ehr_data = AESGCM(aes_key).decrypt(ehr_nonce, ciphertext, None)

    # 6. Save decrypted EHR as CSV
    with open(EHR_OUTPUT_DIR / "EHR_decrypted_hybrid.csv", "wb") as f:
        f.write(ehr_data)

    print("EHR decrypted successfully with hybrid-recovered key!")
    print("Saved as: EHR_decrypted_hybrid.csv")


if __name__ == "__main__":
    main()
