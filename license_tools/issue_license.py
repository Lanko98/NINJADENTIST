"""Issue signed trial (e.g. 30-day) or perpetual device-locked licenses."""

import argparse
import base64
import getpass
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization

from licensing.license_schema import (
    LICENSE_DEVICE_LIMIT,
    LICENSE_SCHEMA_VERSION,
    LICENSE_TYPE_PERPETUAL,
    LICENSE_TYPE_TRIAL,
)


def encode_base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def main():
    parser = argparse.ArgumentParser(description="Issue a Ninja Dentist license.")
    parser.add_argument("--clinic", required=True)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--fingerprint", required=True)
    parser.add_argument("--private-key", required=True)
    parser.add_argument(
        "--type",
        choices=[LICENSE_TYPE_TRIAL, LICENSE_TYPE_PERPETUAL],
        default=LICENSE_TYPE_PERPETUAL,
        help="trial for limited period, perpetual for lifetime.",
    )
    parser.add_argument("--days", type=int, default=30, help="Trial duration in days.")
    parser.add_argument("--output", default="license.txt")

    args = parser.parse_args()

    fingerprint = args.fingerprint.strip().upper()
    if len(fingerprint.replace("-", "")) != 32:
        raise SystemExit("Invalid device fingerprint.")

    if args.type == LICENSE_TYPE_TRIAL and args.days <= 0:
        raise SystemExit("--days must be greater than 0 for trial licenses.")

    password = getpass.getpass("Private key password: ")
    private_key_path = Path(args.private_key)
    if not private_key_path.exists():
        raise SystemExit("Private key file was not found.")

    private_key = serialization.load_pem_private_key(
        private_key_path.read_bytes(),
        password=password.encode("utf-8"),
    )

    now_utc = datetime.now(timezone.utc)
    expires_at = (
        (now_utc + timedelta(days=args.days)).isoformat()
        if args.type == LICENSE_TYPE_TRIAL
        else None
    )

    payload = {
        "schema_version": LICENSE_SCHEMA_VERSION,
        "license_id": str(uuid.uuid4()),
        "clinic_name": args.clinic.strip(),
        "owner_name": args.owner.strip(),
        "device_fingerprint": fingerprint,
        "license_type": args.type,
        "device_limit": LICENSE_DEVICE_LIMIT,
        "issued_at": now_utc.isoformat(),
        "expires_at": expires_at,
    }

    if not payload["clinic_name"] or not payload["owner_name"]:
        raise SystemExit("Clinic and owner names are required.")

    payload_bytes = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    signature = private_key.sign(payload_bytes)
    token = f"{encode_base64url(payload_bytes)}.{encode_base64url(signature)}"

    output_path = Path(args.output)
    output_path.write_text(token, encoding="utf-8")

    print("\nLicense issued successfully.")
    print("Type:", payload["license_type"])
    print("Expires At (UTC):", payload["expires_at"] or "Never (Perpetual)")
    print("License ID:", payload["license_id"])
    print("Output:", output_path.resolve())


if __name__ == "__main__":
    main()
