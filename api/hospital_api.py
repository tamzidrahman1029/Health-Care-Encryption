import os
import json
import hashlib
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from web3 import Web3

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent

app = FastAPI(title="Secure EHR Hospital-to-Hospital Sharing API")

STORAGE_DIR = BASE_DIR / "private_storage"
os.makedirs(STORAGE_DIR, exist_ok=True)

w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:8545"))
contract_address = "0x5FbDB2315678afecb367f032d93F642f64180aa3"

with open(ROOT / "blockchain" / "EHRStorage_ABI.json", "r") as f:
    abi = json.load(f)

contract = w3.eth.contract(address=contract_address, abi=abi)

AUTHORIZED_TOKENS = {
    "Bearer Hospital_B_Secret_Token_2026": "Hospital_B",
    "Bearer Doctor_Alice_Token_123": "Doctor_Alice"
}

def verify_token(authorization: str = Header(...)):
    if authorization not in AUTHORIZED_TOKENS:
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid Authentication Token")
    return AUTHORIZED_TOKENS[authorization]

@app.get("/")
def root():
    return {"status": "Online", "system": "Secure Healthcare EHR Sharing Node"}

@app.get("/api/v1/request-ehr/{patient_id}")
def request_ehr(patient_id: str, caller_identity: str = Depends(verify_token)):
    print(f"\n[+] Request received from: {caller_identity} for Patient: {patient_id}")
    
    # 1. Fetch Metadata from Blockchain
    try:
        records = contract.functions.getRecords(patient_id).call()
        if not records:
            raise HTTPException(status_code=404, detail="No EHR record found on Blockchain for this Patient ID")
        
        # Take the latest record array item
        latest_record = records[-1]
        
        # Access tuple elements based on contract struct: (patientId, fileUrl, sha256Hash, hospital, timestamp)
        file_ref = latest_record[1]
        expected_hash = latest_record[2]
        
        print(f"[+] Blockchain Record Found! File Ref: {file_ref}")
        print(f"[+] Expected SHA-256 Hash from Blockchain: {expected_hash}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Blockchain Read Error: {str(e)}")

    # 2. Fetch Encrypted EHR from Local Storage
    file_path = STORAGE_DIR / f"{patient_id}_EHR.bin"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Encrypted EHR file not found in private storage")

    # 3. SHA-256 Verification
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(8192):
            sha256.update(chunk)
    downloaded_hash = sha256.hexdigest()

    print(f"[+] Local File Calculated SHA-256 Hash: {downloaded_hash}")

    if downloaded_hash.lower() != expected_hash.lower():
        raise HTTPException(
            status_code=400, 
            detail=f"CRITICAL: SHA-256 Hash Mismatch! Local: {downloaded_hash} vs Blockchain: {expected_hash}"
        )

    print(f"[+] Integrity Verified! Local File SHA-256 Hash matches Blockchain Record.")

    return FileResponse(
        path=file_path,
        filename=f"{patient_id}_EHR.bin",
        media_type="application/octet-stream"
    )