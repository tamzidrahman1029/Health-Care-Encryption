from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, mlkem
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

VERSION = b"\x01"
HKDF_INFO = b"EHR-Hybrid-ECC-P256-MLKEM768-AES256GCM-v1"
ECC_CURVE = ec.SECP256R1()
MLKEM_CT_SIZE = 1088
ECC_PUB_SIZE = 65
NONCE_SIZE = 12


@dataclass
class HybridRecipientKeyPair:
    ecc_private: ec.EllipticCurvePrivateKey
    mlkem_private: mlkem.MLKEM768PrivateKey

    @property
    def ecc_public(self) -> ec.EllipticCurvePublicKey:
        return self.ecc_private.public_key()

    @property
    def mlkem_public(self) -> mlkem.MLKEM768PublicKey:
        return self.mlkem_private.public_key()


def generate_recipient_keypair() -> HybridRecipientKeyPair:
    ecc_private = ec.generate_private_key(ECC_CURVE)
    mlkem_private = mlkem.MLKEM768PrivateKey.generate()
    return HybridRecipientKeyPair(ecc_private=ecc_private, mlkem_private=mlkem_private)


def ecc_public_bytes(public_key: ec.EllipticCurvePublicKey) -> bytes:
    return public_key.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )


def ecc_private_bytes(private_key: ec.EllipticCurvePrivateKey) -> bytes:
    return private_key.private_numbers().private_value.to_bytes(32, "big")


def mlkem_public_bytes(public_key: mlkem.MLKEM768PublicKey) -> bytes:
    return public_key.public_bytes_raw()


def mlkem_private_bytes(private_key: mlkem.MLKEM768PrivateKey) -> bytes:
    return private_key.private_bytes_raw()


def save_recipient_keys(
    keypair: HybridRecipientKeyPair,
    prefix: str = "",
) -> dict[str, str]:
    """Save raw recipient keys to the conventional filenames used in this project."""
    paths = {
        "ecc_private": f"{prefix}ecc_private_key_raw.bin",
        "ecc_public": f"{prefix}ecc_public_key_raw.bin",
        "mlkem_private": f"{prefix}mlkem_private_key.bin",
        "mlkem_public": f"{prefix}mlkem_public_key.bin",
    }
    with open(paths["ecc_private"], "wb") as f:
        f.write(ecc_private_bytes(keypair.ecc_private))
    with open(paths["ecc_public"], "wb") as f:
        f.write(ecc_public_bytes(keypair.ecc_public))
    with open(paths["mlkem_private"], "wb") as f:
        f.write(mlkem_private_bytes(keypair.mlkem_private))
    with open(paths["mlkem_public"], "wb") as f:
        f.write(mlkem_public_bytes(keypair.mlkem_public))
    return paths


def keypair_to_bytes(
    keypair: HybridRecipientKeyPair,
) -> dict[str, bytes]:
    """Raw, picklable representation of a recipient keypair (for simulations)."""
    return {
        "ecc_private": ecc_private_bytes(keypair.ecc_private),
        "ecc_public": ecc_public_bytes(keypair.ecc_public),
        "mlkem_private": mlkem_private_bytes(keypair.mlkem_private),
        "mlkem_public": mlkem_public_bytes(keypair.mlkem_public),
    }


def keypair_from_bytes(data: dict[str, bytes]) -> HybridRecipientKeyPair:
    ecc_private = ec.derive_private_key(
        int.from_bytes(data["ecc_private"], "big"), ECC_CURVE
    )
    mlkem_private = mlkem.MLKEM768PrivateKey.from_seed_bytes(data["mlkem_private"])
    return HybridRecipientKeyPair(ecc_private=ecc_private, mlkem_private=mlkem_private)


def load_recipient_keys(prefix: str = "") -> HybridRecipientKeyPair:
    with open(f"{prefix}ecc_private_key_raw.bin", "rb") as f:
        scalar = int.from_bytes(f.read(), "big")
    ecc_private = ec.derive_private_key(scalar, ECC_CURVE)
    with open(f"{prefix}mlkem_private_key.bin", "rb") as f:
        seed = f.read()
    mlkem_private = mlkem.MLKEM768PrivateKey.from_seed_bytes(seed)
    return HybridRecipientKeyPair(ecc_private=ecc_private, mlkem_private=mlkem_private)


def _derive_hybrid_key(
    ss_ecc: bytes,
    ss_kem: bytes,
    eph_pub_raw: bytes,
    kem_ct: bytes,
) -> bytes:
    """Combine both shared secrets with transcript-bound HKDF-SHA256."""
    transcript = VERSION + eph_pub_raw + kem_ct
    salt = hashlib.sha256(transcript).digest()
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        info=HKDF_INFO,
    ).derive(ss_ecc + ss_kem)


def hybrid_encapsulate(
    recipient_ecc_public: ec.EllipticCurvePublicKey,
    recipient_mlkem_public: mlkem.MLKEM768PublicKey,
    aad: bytes = b"",
) -> tuple[bytes, bytes]:
    """Encapsulate to both public keys; returns (hybrid_key, header).

    header = version || ephemeral_ecc_pub || mlkem_ct
    """
    ephemeral_private = ec.generate_private_key(ECC_CURVE)
    eph_pub_raw = ecc_public_bytes(ephemeral_private.public_key())
    ss_ecc = ephemeral_private.exchange(ec.ECDH(), recipient_ecc_public)
    ss_kem, kem_ct = recipient_mlkem_public.encapsulate()
    hybrid_key = _derive_hybrid_key(ss_ecc, ss_kem, eph_pub_raw, kem_ct)
    header = VERSION + eph_pub_raw + kem_ct
    return hybrid_key, header


def hybrid_wrap_key(
    recipient_ecc_public: ec.EllipticCurvePublicKey,
    recipient_mlkem_public: mlkem.MLKEM768PublicKey,
    aes_key: bytes,
) -> bytes:
    """Wrap an AES key under the hybrid ECC + ML-KEM key and return the package."""
    hybrid_key, header = hybrid_encapsulate(
        recipient_ecc_public, recipient_mlkem_public
    )
    nonce = os.urandom(NONCE_SIZE)
    wrapped = AESGCM(hybrid_key).encrypt(nonce, aes_key, header)
    return header + nonce + wrapped


def hybrid_unwrap_key(keypair: HybridRecipientKeyPair, package: bytes) -> bytes:
    """Recover the AES key using BOTH recipient private keys."""
    if len(package) < 1 + ECC_PUB_SIZE + MLKEM_CT_SIZE + NONCE_SIZE + 16:
        raise ValueError("Hybrid package is truncated or malformed")
    if package[0:1] != VERSION:
        raise ValueError("Unsupported hybrid package version")

    offset = 1
    eph_pub_raw = package[offset : offset + ECC_PUB_SIZE]
    offset += ECC_PUB_SIZE
    kem_ct = package[offset : offset + MLKEM_CT_SIZE]
    offset += MLKEM_CT_SIZE
    header = package[:offset]
    nonce = package[offset : offset + NONCE_SIZE]
    wrapped = package[offset + NONCE_SIZE :]

    eph_pub = ec.EllipticCurvePublicKey.from_encoded_point(ECC_CURVE, eph_pub_raw)
    ss_ecc = keypair.ecc_private.exchange(ec.ECDH(), eph_pub)
    ss_kem = keypair.mlkem_private.decapsulate(kem_ct)
    hybrid_key = _derive_hybrid_key(ss_ecc, ss_kem, eph_pub_raw, kem_ct)
    return AESGCM(hybrid_key).decrypt(nonce, wrapped, header)


def hybrid_package_sizes() -> dict[str, int]:
    return {
        "ecc_public_key_bytes": ECC_PUB_SIZE,
        "ecc_private_key_bytes": 32,
        "mlkem_public_key_bytes": 1184,
        "mlkem_private_key_bytes": 64,
        "mlkem_ciphertext_bytes": MLKEM_CT_SIZE,
        "hybrid_public_key_bytes": ECC_PUB_SIZE + 1184,
        "hybrid_private_key_bytes": 32 + 64,
        "hybrid_package_bytes": 1
        + ECC_PUB_SIZE
        + MLKEM_CT_SIZE
        + NONCE_SIZE
        + 32
        + 16,
    }


if __name__ == "__main__":
    import base64

    keypair = generate_recipient_keypair()
    aes_key = base64.b64decode("zWQe5kVgEgpSAYM5LrD+8cBd66p5zMGvmre8TnpTX7w=")
    package = hybrid_wrap_key(
        keypair.ecc_public, keypair.mlkem_public, aes_key
    )
    recovered = hybrid_unwrap_key(keypair, package)
    assert recovered == aes_key
    print("Hybrid ECC + ML-KEM wrap/unwrap: SUCCESS")
    print("Package bytes:", len(package))
    print("Sizes:", hybrid_package_sizes())
