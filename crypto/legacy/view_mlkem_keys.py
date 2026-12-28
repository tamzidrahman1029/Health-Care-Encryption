from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KEYS_DIR = ROOT / "crypto" / "keys"


def show_file(filename):
    path = KEYS_DIR / filename
    with open(path, "rb") as f:
        data = f.read()

    print(f"\n===== {path} =====")
    print("Size:", len(data), "bytes")
    print("Hex:")
    print(data.hex())


show_file("mlkem_public_key.bin")
show_file("mlkem_private_key.bin")
show_file("mlkem_ciphertext.bin")