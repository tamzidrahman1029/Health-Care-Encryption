from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
url = "http://127.0.0.1:8000/api/v1/request-ehr/PATIENT_101"
headers = {
    "Authorization": "Bearer Hospital_B_Secret_Token_2026"
}

print("[+] Sending authenticated EHR sharing request from Hospital B to Hospital API...")
response = requests.get(url, headers=headers)

print(f"[+] HTTP Status Code: {response.status_code}")

if response.status_code == 200:
    output_filename = BASE_DIR / "downloaded_PATIENT_101_EHR.bin"
    with open(output_filename, "wb") as f:
        f.write(response.content)
    
    print(f"[+] SUCCESS! EHR File retrieved & saved as '{output_filename}'")
    print(f"[+] File Size: {len(response.content)} bytes")
    print(f"[+] File Content Payload: {response.content.decode('utf-8')}")
else:
    try:
        print("[+] API Response JSON:", response.json())
    except Exception as e:
        print(f"[-] Request failed: {e}")