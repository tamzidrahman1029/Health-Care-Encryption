from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import base64

ROOT = Path(__file__).resolve().parent.parent
KEYS_DIR = ROOT / "crypto" / "keys"
KEYS_DIR.mkdir(parents=True, exist_ok=True)

key = AESGCM.generate_key(bit_length=256)

with open(KEYS_DIR / "aes_key.txt", "w") as f:
    f.write(base64.b64encode(key).decode())

print("AES-256 key generated successfully!")
print("AES key saved to crypto/keys/aes_key.txt")