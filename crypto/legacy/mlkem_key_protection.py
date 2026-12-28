from cryptography.hazmat.primitives.asymmetric import mlkem
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import base64
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KEYS_DIR = ROOT / "crypto" / "keys"
KEYS_DIR.mkdir(parents=True, exist_ok=True)

with open(KEYS_DIR / "aes_key.txt", "r") as f:
    aes_key = base64.b64decode(f.read().strip())

print("AES key loaded successfully.")


private_key = mlkem.MLKEM768PrivateKey.generate()
public_key = private_key.public_key()

print("ML-KEM-768 key pair generated.")


shared_secret, ciphertext = public_key.encapsulate()

print("ML-KEM encapsulation completed.")


wrapping_key = HKDF(
    algorithm=hashes.SHA256(),
    length=32,
    salt=None,
    info=b"ML-KEM AES-256 key protection"
).derive(shared_secret)

print("Wrapping key derived successfully.")


nonce = os.urandom(12)

protected_aes_key = AESGCM(wrapping_key).encrypt(
    nonce,
    aes_key,
    None
)

print("AES key protected successfully using ML-KEM.")


with open(KEYS_DIR / "mlkem_private_key.bin", "wb") as f:
    f.write(private_key.private_bytes_raw())


with open(KEYS_DIR / "mlkem_public_key.bin", "wb") as f:
    f.write(public_key.public_bytes_raw())


with open(KEYS_DIR / "mlkem_ciphertext.bin", "wb") as f:
    f.write(ciphertext)


with open(KEYS_DIR / "mlkem_protected_aes_key.bin", "wb") as f:
    f.write(nonce + protected_aes_key)


print()
print("ML-KEM AES KEY PROTECTION COMPLETED")
print("Private key      : mlkem_private_key.bin")
print("Public key       : mlkem_public_key.bin")
print("Ciphertext       : mlkem_ciphertext.bin")
print("Protected AES key: mlkem_protected_aes_key.bin")