# Code Organization

The repository root is `D:\Encryption`. Scripts resolve their input, key, and output paths relative to the repository root, so they work even when launched from another working directory.

| Folder | What it contains |
|---|---|
| `api/` | Hospital-to-hospital FastAPI service (`hospital_api.py`) and the encrypted files it serves (`private_storage/`). |
| `api_test/` | Client-side API test and evaluation scripts (`test_api_client.py`, `run_full_evaluation.py`) plus the downloaded API response file. |
| `crypto/` | Production hybrid ECC P-256 + ML-KEM-768 key wrapping (`hybrid_kem.py`, `protect_aes_key.py`, `recover_and_decrypt.py`) and generated key material in `keys/`. |
| `crypto/legacy/` | Original single-branch ECC and ML-KEM prototypes, kept for reference. They read/write the same `crypto/keys/` and `ehr/data/` files. |
| `ehr/` | EHR payload helpers: AES key generation, encryption, SHA-256 hashing, decryption, and upload test. Input files and encrypted artifacts are in `data/`; recovered outputs are in `decrypted/`. |
| `benchmarks/` | Crypto key-protection benchmark, EHR payload benchmark, and multi-hospital simulation. All generated CSV/JSON results are in `results/`. |
| `security/` | Automated cryptographic security test suite (`security_tests.py`) and its reports in `results/`. |
| `blockchain/` | `EHRStorage.sol`, Hardhat configuration/deployment/benchmark/audit scripts, `EHRStorage_ABI.json`, compiled artifacts, and benchmark outputs in `results/`. |
| `HospitalB_Node/` | Hospital A to Hospital B end-to-end sharing demo (`hospital_b_receive.py`) and the encrypted sample file produced by the demo. |
| `storage/` | Local off-chain object storage services (`fastapi_storage.py` and legacy `legacy/storage_server.py`) plus stored encrypted files in `ehr_object_storage/`. |
| `paper/` | IEEEtran LaTeX source (`main.tex`), compiled PDF (`main.pdf`), generated figures (`figures/`), and submission checklist (`README.md`). |

## Common Commands

Run Python commands from the repository root:

```powershell
python crypto/hybrid_kem.py
python crypto/protect_aes_key.py
python crypto/recover_and_decrypt.py

python benchmarks/benchmark_ecc_vs_mlkem.py
python benchmarks/benchmark_ehr_operations.py
python security/security_tests.py

python storage/fastapi_storage.py
python -m uvicorn api.hospital_api:app --port 8000
```

Blockchain and on-chain simulation commands:

```powershell
cd blockchain
npx hardhat node
node benchmark_blockchain.js
node test_security_audit.js
node test_e2e_latency.js
cd ..

# With the Hardhat node still running:
python blockchain/test_scalability.py
python benchmarks/simulate_multi_hospital.py
```
