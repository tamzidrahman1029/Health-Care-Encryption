import time
import os
import base64

from cryptography.hazmat.primitives.asymmetric import ec, mlkem
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


# ============================================================
# LOAD AES KEY
# ============================================================

with open("aes_key.txt", "r") as f:
    aes_key = base64.b64decode(f.read().strip())

print("AES key loaded successfully.")


# ============================================================
# ECC BENCHMARK
# ============================================================

print("\n========== ECC ==========")


# ============================================================
# ECC KEY GENERATION
# ============================================================

start = time.perf_counter()

ecc_private = ec.generate_private_key(
    ec.SECP256R1()
)

ecc_public = ecc_private.public_key()

ecc_keygen_time = (
    time.perf_counter() - start
) * 1000


# ============================================================
# ECC PUBLIC KEY SIZE
# ============================================================

ecc_public_bytes = ecc_public.public_bytes(
    encoding=serialization.Encoding.X962,
    format=serialization.PublicFormat.UncompressedPoint
)

ecc_public_size = len(
    ecc_public_bytes
)


# ============================================================
# ECC PRIVATE KEY SIZE
# ============================================================

ecc_private_bytes = (
    ecc_private
    .private_numbers()
    .private_value
    .to_bytes(
        32,
        "big"
    )
)

ecc_private_size = len(
    ecc_private_bytes
)


# ============================================================
# ECC SHARED SECRET
# ============================================================

start = time.perf_counter()

ecc_shared_secret = ecc_private.exchange(
    ec.ECDH(),
    ecc_public
)

ecc_shared_time = (
    time.perf_counter() - start
) * 1000


# ============================================================
# ECC HKDF
# ============================================================

ecc_wrapping_key = HKDF(
    algorithm=hashes.SHA256(),
    length=32,
    salt=None,
    info=b"ECC AES key protection"
).derive(
    ecc_shared_secret
)


# ============================================================
# ECC AES KEY PROTECTION
# ============================================================

ecc_nonce = os.urandom(12)

start = time.perf_counter()

ecc_protected_key = AESGCM(
    ecc_wrapping_key
).encrypt(
    ecc_nonce,
    aes_key,
    None
)

ecc_protection_time = (
    time.perf_counter() - start
) * 1000


# ============================================================
# ECC AES KEY RECOVERY
# ============================================================

start = time.perf_counter()

ecc_recovered_key = AESGCM(
    ecc_wrapping_key
).decrypt(
    ecc_nonce,
    ecc_protected_key,
    None
)

ecc_recovery_time = (
    time.perf_counter() - start
) * 1000


# ============================================================
# ECC PROTECTED AES KEY SIZE
# ============================================================

ecc_protected_key_size = (
    len(ecc_protected_key)
    + len(ecc_nonce)
)


# ============================================================
# ECC RESULTS
# ============================================================

print(
    "Key Generation Time :",
    round(ecc_keygen_time, 4),
    "ms"
)

print(
    "Shared Secret Time  :",
    round(ecc_shared_time, 4),
    "ms"
)

print(
    "Protection Time     :",
    round(ecc_protection_time, 4),
    "ms"
)

print(
    "Recovery Time       :",
    round(ecc_recovery_time, 4),
    "ms"
)

print(
    "Private Key Size    :",
    ecc_private_size,
    "bytes"
)

print(
    "Public Key Size     :",
    ecc_public_size,
    "bytes"
)

print(
    "Protected Key Size  :",
    ecc_protected_key_size,
    "bytes"
)


# ============================================================
# ML-KEM-768 BENCHMARK
# ============================================================

print("\n========== ML-KEM-768 ==========")


# ============================================================
# ML-KEM KEY GENERATION
# ============================================================

start = time.perf_counter()

mlkem_private = (
    mlkem.MLKEM768PrivateKey.generate()
)

mlkem_public = (
    mlkem_private.public_key()
)

mlkem_keygen_time = (
    time.perf_counter() - start
) * 1000


# ============================================================
# ML-KEM PRIVATE KEY SIZE
# ============================================================

mlkem_private_bytes = (
    mlkem_private.private_bytes_raw()
)

mlkem_private_size = len(
    mlkem_private_bytes
)


# ============================================================
# ML-KEM PUBLIC KEY SIZE
# ============================================================

mlkem_public_bytes = (
    mlkem_public.public_bytes_raw()
)

mlkem_public_size = len(
    mlkem_public_bytes
)


# ============================================================
# ML-KEM ENCAPSULATION
# ============================================================

start = time.perf_counter()

mlkem_shared_secret, mlkem_ciphertext = (
    mlkem_public.encapsulate()
)

mlkem_encapsulation_time = (
    time.perf_counter() - start
) * 1000


# ============================================================
# ML-KEM HKDF
# ============================================================

mlkem_wrapping_key = HKDF(
    algorithm=hashes.SHA256(),
    length=32,
    salt=None,
    info=b"ML-KEM AES-256 key protection"
).derive(
    mlkem_shared_secret
)


# ============================================================
# ML-KEM AES KEY PROTECTION
# ============================================================

mlkem_nonce = os.urandom(12)

start = time.perf_counter()

mlkem_protected_key = AESGCM(
    mlkem_wrapping_key
).encrypt(
    mlkem_nonce,
    aes_key,
    None
)

mlkem_protection_time = (
    time.perf_counter() - start
) * 1000


# ============================================================
# ML-KEM DECAPSULATION
# ============================================================

start = time.perf_counter()

mlkem_recovered_secret = (
    mlkem_private.decapsulate(
        mlkem_ciphertext
    )
)

mlkem_decapsulation_time = (
    time.perf_counter() - start
) * 1000


# ============================================================
# ML-KEM RECOVER WRAPPING KEY
# ============================================================

mlkem_recovered_wrapping_key = HKDF(
    algorithm=hashes.SHA256(),
    length=32,
    salt=None,
    info=b"ML-KEM AES-256 key protection"
).derive(
    mlkem_recovered_secret
)


# ============================================================
# ML-KEM AES KEY RECOVERY
# ============================================================

start = time.perf_counter()

mlkem_recovered_key = AESGCM(
    mlkem_recovered_wrapping_key
).decrypt(
    mlkem_nonce,
    mlkem_protected_key,
    None
)

mlkem_recovery_time = (
    time.perf_counter() - start
) * 1000


# ============================================================
# ML-KEM CIPHERTEXT SIZE
# ============================================================

mlkem_ciphertext_size = len(
    mlkem_ciphertext
)


# ============================================================
# ML-KEM PROTECTED AES KEY SIZE
# ============================================================

mlkem_protected_key_size = (
    len(mlkem_protected_key)
    + len(mlkem_nonce)
)


# ============================================================
# ML-KEM RESULTS
# ============================================================

print(
    "Key Generation Time :",
    round(mlkem_keygen_time, 4),
    "ms"
)

print(
    "Encapsulation Time  :",
    round(mlkem_encapsulation_time, 4),
    "ms"
)

print(
    "Protection Time     :",
    round(mlkem_protection_time, 4),
    "ms"
)

print(
    "Decapsulation Time  :",
    round(mlkem_decapsulation_time, 4),
    "ms"
)

print(
    "Recovery Time       :",
    round(mlkem_recovery_time, 4),
    "ms"
)

print(
    "Private Key Size    :",
    mlkem_private_size,
    "bytes"
)

print(
    "Public Key Size     :",
    mlkem_public_size,
    "bytes"
)

print(
    "Ciphertext Size     :",
    mlkem_ciphertext_size,
    "bytes"
)

print(
    "Protected Key Size  :",
    mlkem_protected_key_size,
    "bytes"
)


# ============================================================
# VERIFICATION
# ============================================================

print("\n========== VERIFICATION ==========")


# ECC VERIFICATION

if ecc_recovered_key == aes_key:

    print(
        "ECC AES Key Recovery     : SUCCESS"
    )

else:

    print(
        "ECC AES Key Recovery     : FAILED"
    )


# ML-KEM VERIFICATION

if mlkem_recovered_key == aes_key:

    print(
        "ML-KEM AES Key Recovery  : SUCCESS"
    )

else:

    print(
        "ML-KEM AES Key Recovery  : FAILED"
    )


# ============================================================
# FINAL COMPARISON
# ============================================================

print("\n========== FINAL COMPARISON ==========")


# ECC TOTAL KEY PROTECTION TIME

ecc_total_protection_time = (
    ecc_keygen_time
    + ecc_shared_time
    + ecc_protection_time
)


# ML-KEM TOTAL KEY PROTECTION TIME

mlkem_total_protection_time = (
    mlkem_keygen_time
    + mlkem_encapsulation_time
    + mlkem_protection_time
)


# ECC TOTAL RECOVERY TIME

ecc_total_recovery_time = (
    ecc_shared_time
    + ecc_recovery_time
)


# ML-KEM TOTAL RECOVERY TIME

mlkem_total_recovery_time = (
    mlkem_decapsulation_time
    + mlkem_recovery_time
)


# ============================================================
# PRINT FINAL COMPARISON
# ============================================================

print(
    "ECC Total Key Protection Time :",
    round(
        ecc_total_protection_time,
        4
    ),
    "ms"
)


print(
    "ML-KEM Total Key Protection Time :",
    round(
        mlkem_total_protection_time,
        4
    ),
    "ms"
)


print(
    "ECC Total Recovery Time :",
    round(
        ecc_total_recovery_time,
        4
    ),
    "ms"
)


print(
    "ML-KEM Total Recovery Time :",
    round(
        mlkem_total_recovery_time,
        4
    ),
    "ms"
)


# ============================================================
# BENCHMARK COMPLETED
# ============================================================

print(
    "\n========== BENCHMARK COMPLETED =========="
)