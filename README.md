# Secure EHR Sharing Framework

Implementation and experiment artifacts for a secure hospital-to-hospital EHR sharing framework using:

- AES-256-GCM for EHR payload encryption
- Hybrid ECC P-256 + ML-KEM-768 for AES key protection
- Solidity smart contract on a local Hardhat blockchain for metadata and access control
- Local off-chain object storage for encrypted EHR files

See `CODE_STRUCTURE.md` for the folder-by-folder map and run commands.
See `REVISION_SUMMARY.md` for the final measured results.
See `paper/main.pdf` for the IEEE-format manuscript and `paper/README.md` for compilation instructions and the pre-submission checklist.
