# IEEE Paper Manuscript

This folder contains the IEEE conference-format manuscript for:

**A Secure EHR Sharing Framework for Bangladesh Healthcare Using AES-256-GCM, ECC and ML-KEM with Blockchain and IPFS**

## Contents

| File | Purpose |
|---|---|
| `main.tex` | Complete IEEEtran manuscript source (abstract, 8 sections, 8 tables, 3 figures, 28 references). |
| `main.pdf` | Compiled 11-page PDF (current build). |
| `figures/generate_figures.py` | Regenerates all vector PDF and PNG preview figures from the final benchmark JSON files. |
| `figures/architecture.pdf` / `.png` | System and protocol architecture diagram. |
| `figures/crypto_timings.pdf` / `.png` | Interleaved key-protection and stage-sum consistency plots. |
| `figures/multi_hospital_scaling.pdf` / `.png` | Crypto-only versus on-chain scaling and latency decomposition. |

## Reproduce the Build

Run from the repository root (`D:\Encryption`):

```powershell
& 'C:\Users\Tamzid\AppData\Local\Programs\Python\Python313\python.exe' paper\figures\generate_figures.py
& 'C:\Users\Tamzid\AppData\Local\Temp\opencode\tectonic\tectonic.exe' -X compile paper\main.tex --keep-logs
```

Alternatively, upload `paper/main.tex` and the `paper/figures/` folder to Overleaf and compile with pdfLaTeX/XeLaTeX. Tectonic 0.17.0 on Windows prints a harmless `Fontconfig error: Cannot load default config file` message but still produces `paper/main.pdf`; the current build has no overfull boxes, undefined references, or undefined citations.

Figure data is read from:

- `benchmarks/results/crypto_benchmark_summary.json`
- `benchmarks/results/multi_hospital_results.json`

## Manuscript Scope Note

The final code stores encrypted EHR objects in a local FastAPI object store on port 9000, not a running IPFS daemon. The paper describes this accurately as an **IPFS-compatible off-chain object store**: the on-chain `fileRef` is an opaque string that can hold an IPFS CID without changing the contract or cryptographic protocol. Full IPFS cluster deployment, pinning, and network evaluation are stated as future work. The manuscript also explicitly documents the prototype limitations: synthetic EHR data, local Hardhat chain, public `grantAccess`/`revokeAccess` calls with an unused `onlyOwner` modifier, static API bearer tokens, plaintext on-chain patient IDs, local key storage, and in-memory/out-of-band handoff of the hybrid key package.

## Pre-Submission Checklist

1. **Replace author placeholders.** In `main.tex`, replace `First A. Author`, `Second B. Author`, `Third C. Author`, the department/university/address block, and the placeholder emails. Update the `\thanks` note as required by the target venue.
2. **Run an external similarity check.** Submit the final PDF to Turnitin or iThenticate and aim for a similarity score below 30%; no external similarity check has been run for this repository copy.
3. **Verify venue formatting.** Confirm the target conference's page limit, template version, anonymization rules, and reference style. The current manuscript is 11 pages in IEEEtran conference format.
4. **Recheck headline numbers.** Compare the abstract and Section VI values against the final CSV/JSON files listed in the paper's references [23]-[28]. All numbers currently match the preserved final results.
5. **Confirm the IPFS scope statement.** If a real IPFS cluster is later evaluated, update the abstract, Fig. 1, Section V, and Sections VII/VIII rather than leaving the "local FastAPI object store" caveat in place.
6. **Recompile and inspect.** Rebuild `main.pdf` after any edit and check for overfull boxes, missing references, and table/figure placement.
7. **Add acknowledgments/funding if applicable.** None are currently included.

## Data Provenance

All experimental results in the manuscript come from the final repository artifacts:

- Hybrid/ECC/ML-KEM 500-trial interleaved benchmark: `benchmarks/results/crypto_benchmark_summary.json`
- EHR payload benchmark (50 trials per payload size): `benchmarks/results/ehr_operations_summary.json`
- Multi-hospital crypto-only and on-chain simulation: `benchmarks/results/multi_hospital_results.json`
- Hardhat blockchain latency/gas benchmark: `blockchain/results/blockchain_benchmark_summary.csv` and `blockchain/results/blockchain_benchmark_results.json`
- Security test results: `security/results/security_tests_summary.json` (12/12 passed)
- Smart-contract audit results: printed by `blockchain/test_security_audit.js` (5/5 scenarios passed; no separate JSON result file is saved by that script)

`EHR.csv` is synthetic and contains no real patient data.
