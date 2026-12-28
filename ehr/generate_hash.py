import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "ehr" / "data"

with open(DATA_DIR / "encrypted_EHR.bin", "rb") as f:
    data = f.read()

file_hash = hashlib.sha256(data).hexdigest()

with open(DATA_DIR / "ehr_hash.txt", "w") as f:
    f.write(file_hash)

print("SHA-256 hash generated successfully!")
print("Saved to ehr/data/ehr_hash.txt")
print("Hash:", file_hash)