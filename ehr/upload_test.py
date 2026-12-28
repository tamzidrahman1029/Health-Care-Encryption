import requests
import hashlib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORAGE_URL = "http://127.0.0.1:9000/upload"
FILE_PATH = ROOT / "ehr" / "data" / "encrypted_EHR.bin"

def compute_sha256(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(8192):
            sha256.update(chunk)
    return sha256.hexdigest()

if __name__ == "__main__":
    if not os.path.exists(FILE_PATH):
        print(f"[-] Error: {FILE_PATH} file is missing!")
    else:
        # 1. Local SHA-256 Hash Generation
        local_hash = compute_sha256(FILE_PATH)
        print(f"[+] Local Encrypted EHR SHA-256: {local_hash}")

        # 2. Upload to Private Object Storage
        with open(FILE_PATH, "rb") as f:
            files = {"file": (FILE_PATH.name, f, "application/octet-stream")}
            response = requests.post(STORAGE_URL, files=files)

        if response.status_code == 200:
            res_data = response.json()
            print("[+] Upload Successful!")
            print(f"[+] File Reference/URL: {res_data['file_url']}")
            print(f"[+] Saved Path: {res_data['storage_path']}")
        else:
            print(f"[-] Upload Failed! Status Code: {response.status_code}")