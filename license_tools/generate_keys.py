"""Generate Ed25519 signing keys for Ninja Dentist."""

import base64
import getpass

from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)


def main():
    print("Ninja Dentist - License Key Generator")
    print("-------------------------------------")

    password = getpass.getpass(
        "Enter a strong password for the private key: "
    )

    confirm = getpass.getpass(
        "Confirm password: "
    )

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if password != confirm:
        print("Passwords do not match.")
        return

    output_directory = Path("ninja_license_keys")
    output_directory.mkdir(exist_ok=True)

    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()

    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(
            password.encode("utf-8")
        )
    )

    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )

    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    private_path = output_directory / "private_key.pem"
    public_path = output_directory / "public_key.pem"

    if private_path.exists() or public_path.exists():
        print("Key files already exist. No files were overwritten.")
        return

    private_path.write_bytes(private_bytes)
    public_path.write_bytes(public_pem)

    public_key_b64 = base64.b64encode(
        public_bytes
    ).decode("ascii")

    print("\nKeys generated successfully.")
    print("Private key:", private_path.resolve())
    print("Public key:", public_path.resolve())

    print("\nCopy this value into licensing/license_schema.py:")
    print("\nPUBLIC_KEY_B64 =")
    print(f'"{public_key_b64}"')

    print("\nIMPORTANT:")
    print("Never upload the private key to GitHub.")
    print("Keep a secure backup of the private key and password.")


if __name__ == "__main__":
    main()
