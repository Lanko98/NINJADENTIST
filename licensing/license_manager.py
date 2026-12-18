"""Ninja Dentist license verification and storage."""

import base64
import json
import os

from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PublicKey
)

from .device import get_device_fingerprint
from .license_schema import (
    LICENSE_SCHEMA_VERSION,
    LICENSE_TYPE_PERPETUAL,
    LICENSE_DEVICE_LIMIT,
    PUBLIC_KEY_B64,
)


def get_license_directory():
    app_data = os.environ.get("APPDATA")

    if app_data:
        base = Path(app_data)
    else:
        base = Path.home()

    directory = base / "NinjaDentist"
    directory.mkdir(parents=True, exist_ok=True)

    return directory


def get_license_path():
    return get_license_directory() / "license.json"


def decode_base64url(value):
    padding = "=" * (-len(value) % 4)

    return base64.urlsafe_b64decode(
        value + padding
    )


def encode_base64url(value):
    return base64.urlsafe_b64encode(
        value
    ).decode("ascii").rstrip("=")


def get_public_key():
    if not PUBLIC_KEY_B64 or PUBLIC_KEY_B64 == "REPLACE_WITH_PUBLIC_KEY":
        raise RuntimeError(
            "The public verification key has not been configured."
        )

    raw_key = base64.b64decode(PUBLIC_KEY_B64)

    return Ed25519PublicKey.from_public_bytes(raw_key)


def verify_license_token(token):
    try:
        parts = token.strip().split(".")

        if len(parts) != 2:
            return False, "صيغة مفتاح الترخيص غير صحيحة.", None

        payload_encoded, signature_encoded = parts

        payload_bytes = decode_base64url(payload_encoded)
        signature = decode_base64url(signature_encoded)

        public_key = get_public_key()

        public_key.verify(
            signature,
            payload_bytes
        )

        payload = json.loads(
            payload_bytes.decode("utf-8")
        )

        if payload.get("schema_version") != LICENSE_SCHEMA_VERSION:
            return False, "إصدار الترخيص غير مدعوم.", None

        if payload.get("license_type") != LICENSE_TYPE_PERPETUAL:
            return False, "نوع الترخيص غير صحيح.", None

        if payload.get("device_limit") != LICENSE_DEVICE_LIMIT:
            return False, "عدد الأجهزة في الترخيص غير صحيح.", None

        if not payload.get("license_id"):
            return False, "رقم الترخيص غير موجود.", None

        if not payload.get("clinic_name"):
            return False, "اسم العيادة غير موجود.", None

        if not payload.get("owner_name"):
            return False, "اسم صاحب العيادة غير موجود.", None

        current_fingerprint = get_device_fingerprint()

        if payload.get("device_fingerprint") != current_fingerprint:
            return False, "هذا الترخيص مخصص لجهاز آخر.", None

        return True, "الترخيص صالح.", payload

    except InvalidSignature:
        return False, "التوقيع الرقمي للترخيص غير صالح.", None

    except Exception as error:
        return False, f"تعذر التحقق من الترخيص: {error}", None


def save_license(token):
    valid, message, payload = verify_license_token(token)

    if not valid:
        return False, message

    license_data = {
        "license_key": token.strip()
    }

    license_path = get_license_path()

    temporary_path = license_path.with_suffix(".tmp")

    with open(
        temporary_path,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            license_data,
            file,
            ensure_ascii=False,
            indent=2
        )

    temporary_path.replace(license_path)

    return True, "تم حفظ الترخيص بنجاح."


def load_license():
    license_path = get_license_path()

    if not license_path.exists():
        return False, "لم يتم تفعيل البرنامج.", None

    try:
        with open(
            license_path,
            "r",
            encoding="utf-8"
        ) as file:
            data = json.load(file)

        token = data.get("license_key", "")

        if not token:
            return False, "ملف الترخيص فارغ.", None

        return verify_license_token(token)

    except Exception as error:
        return False, f"تعذر قراءة ملف الترخيص: {error}", None


def is_license_valid():
    valid, _, _ = load_license()
    return valid
