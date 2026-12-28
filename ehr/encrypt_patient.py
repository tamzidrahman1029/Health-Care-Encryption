from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import base64
import os

ROOT = Path(__file__).resolve().parent.parent
KEYS_DIR = ROOT / "crypto" / "keys"
DATA_DIR = ROOT / "ehr" / "data"

with open(KEYS_DIR / "aes_key.txt", "r") as f:
    key = base64.b64decode(f.read().strip())

with open(DATA_DIR / "EHR.csv", "rb") as f:
    data = f.read()

aes = AESGCM(key)

nonce = os.urandom(12)

encrypted_data = aes.encrypt(nonce, data, None)

with open(DATA_DIR / "encrypted_EHR.bin", "wb") as f:
    f.write(nonce + encrypted_data)

print("EHR encrypted successfully!")
print("Encrypted file: ehr/data/encrypted_EHR.bin")