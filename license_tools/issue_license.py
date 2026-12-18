"""Issue signed perpetual licenses for Ninja Dentist."""

import argparse
import base64
import getpass
import json
import uuid

from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization

from licensing.device import get_device_fingerprint
from licensing.license_schema import (
    LICENSE_SCHEMA_VERSION,
    LICENSE_TYPE_PERPETUAL,
    LICENSE_DEVICE_LIMIT,
)


def encode_base64url(value):
    return base64.urlsafe_b64encode(
        value
    ).decode("ascii").rstrip("=")


def main():
    parser = argparse.ArgumentParser(
        description="Issue a Ninja Dentist license."
    )

    parser.add_argument("--clinic", required=True)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--fingerprint", required=True)
    parser.add_argument("--private-key", required=True)
    parser.add_argument("--output", default="license.txt")

    args = parser.parse_args()

    fingerprint = args.fingerprint.strip().upper()

    if len(fingerprint.replace("-", "")) != 32:
        raise SystemExit("Invalid device fingerprint.")

    password = getpass.getpass(
        "Private key password: "
    )

    private_key_path = Path(args.private_key)

    if not private_key_path.exists():
        raise SystemExit("Private key file was not found.")

    private_key_data = private_key_path.read_bytes()

    private_key = serialization.load_pem_private_key(
        private_key_data,
        password=password.encode("utf-8")
    )

    payload = {
        "schema_version": LICENSE_SCHEMA_VERSION,
        "license_id": str(uuid.uuid4()),
        "clinic_name": args.clinic.strip(),
        "owner_name": args.owner.strip(),
        "device_fingerprint": fingerprint,
        "license_type": LICENSE_TYPE_PERPETUAL,
        "device_limit": LICENSE_DEVICE_LIMIT,
        "issued_at": datetime.now(
            timezone.utc
        ).isoformat()
    }

    if not payload["clinic_name"] or not payload["owner_name"]:
        raise SystemExit("Clinic and owner names are required.")

    payload_bytes = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    signature = private_key.sign(payload_bytes)

    token = (
        encode_base64url(payload_bytes)
        + "."
        + encode_base64url(signature)
    )

    output_path = Path(args.output)

    output_path.write_text(
        token,
        encoding="utf-8"
    )

    print("\nLicense issued successfully.")
    print("Clinic:", payload["clinic_name"])
    print("License ID:", payload["license_id"])
    print("Output:", output_path.resolve())


if __name__ == "__main__":
    main()
