from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import mlkem
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parents[2]
KEYS_DIR = ROOT / "crypto" / "keys"
DATA_DIR = ROOT / "ehr" / "data"
OUTPUT_DIR = ROOT / "ehr" / "decrypted"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


with open(KEYS_DIR / "mlkem_private_key.bin", "rb") as f:
    private_key_seed = f.read()

private_key = mlkem.MLKEM768PrivateKey.from_seed_bytes(
    private_key_seed
)

print("ML-KEM private key loaded.")


with open(KEYS_DIR / "mlkem_ciphertext.bin", "rb") as f:
    mlkem_ciphertext = f.read()

print("ML-KEM ciphertext loaded.")


shared_secret = private_key.decapsulate(
    mlkem_ciphertext
)

print("Shared secret recovered.")


wrapping_key = HKDF(
    algorithm=hashes.SHA256(),
    length=32,
    salt=None,
    info=b"ML-KEM AES-256 key protection"
).derive(shared_secret)

print("Wrapping key recovered.")


with open(KEYS_DIR / "mlkem_protected_aes_key.bin", "rb") as f:
    protected_data = f.read()

nonce = protected_data[:12]

protected_aes_key = protected_data[12:]


aes_key = AESGCM(wrapping_key).decrypt(
    nonce,
    protected_aes_key,
    None
)

print("AES key recovered successfully.")


with open(DATA_DIR / "encrypted_EHR.bin", "rb") as f:
    encrypted_EHR_data = f.read()

ehr_nonce = encrypted_EHR_data[:12]

ehr_ciphertext = encrypted_EHR_data[12:]


ehr_data = AESGCM(aes_key).decrypt(
    ehr_nonce,
    ehr_ciphertext,
    None
)

print("EHR record decrypted successfully.")


output_file = OUTPUT_DIR / "EHR_decrypted_mlkem.csv"

with open(output_file, "wb") as f:
    f.write(ehr_data)


print()
print("ML-KEM DECRYPTION COMPLETED")
print("Decrypted file:", output_file)