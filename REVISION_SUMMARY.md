# Revision Summary - Hybrid EHR Sharing Implementation

This repository (`D:\Encryption`) contains the corrected implementation and experiment outputs for the paper *A Secure EHR Sharing Framework for Bangladesh Healthcare Using AES-256-GCM, ECC and ML-KEM with Blockchain and IPFS*.

## Code and Results Layout

- `crypto/hybrid_kem.py` - true hybrid ECC P-256 ECDH + ML-KEM-768 key wrapping/unwrapping with transcript-bound HKDF-SHA256 and AES-256-GCM.
- `crypto/protect_aes_key.py`, `crypto/recover_and_decrypt.py` - hybrid key protection and recovery workflow. Keys and protected packages are stored in `crypto/keys/`.
- `crypto/legacy/` - original single-branch ECC and ML-KEM prototypes kept for reference.
- `ehr/` - AES-GCM encryption, SHA-256 hashing, decryption, and upload helpers. Input/encrypted data is in `ehr/data/`; decrypted outputs are in `ehr/decrypted/`.
- `benchmarks/benchmark_ecc_vs_mlkem.py` - same-session interleaved benchmark (500 trials/scheme, order-balanced, component and end-to-end timings).
- `benchmarks/benchmark_ehr_operations.py` - AES-GCM and SHA-256 payload timings.
- `benchmarks/simulate_multi_hospital.py` - crypto-only scaling (2-16 hospitals) and full on-chain workflow (2-8 hospitals).
- `benchmarks/results/` - benchmark CSV/JSON outputs and simulation storage files.
- `security/security_tests.py` - 12 hybrid cryptographic security tests; reports are in `security/results/`.
- `blockchain/` - `EHRStorage.sol`, Hardhat benchmarks, `EHRStorage_ABI.json`, and results in `blockchain/results/`.
- `api/`, `api_test/`, `storage/`, `HospitalB_Node/` - sharing service, API client tests, off-chain storage services, and Hospital A to B demonstration.
- See `CODE_STRUCTURE.md` for the full folder map and run commands.

## Headline Numbers (final run)

- Hybrid protect: 1.8761 ms mean (median 1.7296, std 0.4589); recovery: 0.7412 ms (median 0.6702, std 0.1865).
- Component sum vs measured end-to-end differences: 0.75%-2.92%.
- Blockchain: `addRecord` 181.6 ms / 301,000 gas; `grantAccess` 168.6 ms / 47,944 gas; `revokeAccess` 180.5 ms / 26,022 gas; read 26.2 ms.
- Multi-hospital crypto-only throughput: 742.5 / 1,239.7 / 1,372.7 / 824.7 tx/s for 2 / 4 / 8 / 16 hospitals.
- Multi-hospital on-chain throughput: 4.15 / 5.75 / 6.12 tx/s for 2 / 4 / 8 hospitals.
- Security: 12/12 hybrid crypto tests and 5/5 smart-contract audit tests passed.

## Notes

- The Hardhat node used for the on-chain experiments has been stopped.
- Final benchmark and security result files are preserved under each component's `results/` folder.
