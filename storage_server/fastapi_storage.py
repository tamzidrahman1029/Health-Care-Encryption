import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
import uvicorn

app = FastAPI(title="Private EHR Object Storage")

# Storage directory inside storage_server folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_DIR = os.path.join(BASE_DIR, "ehr_object_storage")
os.makedirs(STORAGE_DIR, exist_ok=True)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    file_path = os.path.join(STORAGE_DIR, file.filename)
    
    # Save encrypted file in chunks
    with open(file_path, "wb") as buffer:
        while chunk := await file.read(1024 * 1024):  # 1MB chunks
            buffer.write(chunk)
            
    file_ref = f"http://127.0.0.1:9000/files/{file.filename}"
    return {"message": "Encrypted file stored successfully", "file_reference": file_ref}

@app.get("/files/{filename}")
async def get_file(filename: str):
    file_path = os.path.join(STORAGE_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path=file_path, filename=filename, media_type='application/octet-stream')

if __name__ == "__main__":
    print("[+] FastAPI Private Object Storage running on http://127.0.0.1:9000")
    uvicorn.run(app, host="127.0.0.1", port=9000)