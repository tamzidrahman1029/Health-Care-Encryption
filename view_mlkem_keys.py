def show_file(filename):
    with open(filename, "rb") as f:
        data = f.read()

    print(f"\n===== {filename} =====")
    print("Size:", len(data), "bytes")
    print("Hex:")
    print(data.hex())


show_file("mlkem_public_key.bin")
show_file("mlkem_private_key.bin")
show_file("mlkem_ciphertext.bin")