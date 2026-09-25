import hashlib

with open("encrypted_EHR.bin", "rb") as f:
    data = f.read()

file_hash = hashlib.sha256(data).hexdigest()

with open("ehr_hash.txt", "w") as f:
    f.write(file_hash)

print("SHA-256 hash generated successfully!")
print("Hash:", file_hash)