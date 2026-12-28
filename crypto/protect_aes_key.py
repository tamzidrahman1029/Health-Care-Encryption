import base64
import os
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
KEYS_DIR = BASE_DIR / "keys"
KEYS_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BASE_DIR))

from hybrid_kem import (
    generate_recipient_keypair,
    hybrid_wrap_key,
    save_recipient_keys,
)


def main() -> None:
    # 1. Read the existing AES-256 key
    with open(KEYS_DIR / "aes_key.txt", "r") as f:
        aes_key = base64.b64decode(f.read().strip())
    if len(aes_key) != 32:
        raise ValueError("Expected a 32-byte AES-256 key")

    # 2. Generate recipient hybrid key pair (ECC P-256 + ML-KEM-768)
    keypair = generate_recipient_keypair()
    save_recipient_keys(keypair, prefix=str(KEYS_DIR) + os.sep)
    # Also keep PEM ECC keys for tooling compatibility (public material only).
    with open(KEYS_DIR / "ecc_private_key.pem", "wb") as f:
        f.write(
            keypair.ecc_private.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )
    with open(KEYS_DIR / "ecc_public_key.pem", "wb") as f:
        f.write(
            keypair.ecc_public.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        )

    # 3. Wrap the AES key using BOTH ECC ECDH and ML-KEM-768
    package = hybrid_wrap_key(
        keypair.ecc_public, keypair.mlkem_public, aes_key
    )

    # 4. Save hybrid package
    with open(KEYS_DIR / "hybrid_protected_aes_key.bin", "wb") as f:
        f.write(package)

    print("AES key protected successfully using hybrid ECC + ML-KEM-768!")
    print(f"Package size: {len(package)} bytes")
    print("Saved to hybrid_protected_aes_key.bin")
    print("Recipient keys: ecc_*_key_raw.bin, ecc_*_key.pem, mlkem_*_key.bin")


if __name__ == "__main__":
    main()
