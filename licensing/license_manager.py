"""Ninja Dentist license verification, trial tracking, and storage."""

import base64
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .device import get_device_fingerprint
from .license_schema import (
    LICENSE_DEVICE_LIMIT,
    LICENSE_SCHEMA_VERSION,
    LICENSE_TYPE_PERPETUAL,
    LICENSE_TYPE_TRIAL,
    PUBLIC_KEY_B64,
    VALID_LICENSE_TYPES,
)


def get_license_directory() -> Path:
    app_data = os.environ.get("APPDATA")
    base = Path(app_data) if app_data else Path.home()
    directory = base / "NinjaDentist"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def get_license_path() -> Path:
    return get_license_directory() / "license.json"


def get_clock_state_path() -> Path:
    return get_license_directory() / "clock_state.json"


def decode_base64url(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def encode_base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def get_public_key() -> Ed25519PublicKey:
    if not PUBLIC_KEY_B64 or PUBLIC_KEY_B64 == "REPLACE_WITH_PUBLIC_KEY":
        raise RuntimeError("The public verification key has not been configured.")
    raw_key = base64.b64decode(PUBLIC_KEY_B64)
    return Ed25519PublicKey.from_public_bytes(raw_key)


def _parse_iso_utc(value: str) -> datetime:
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _clock_checksum(fingerprint: str, license_id: str, last_seen_iso: str) -> str:
    raw = f"{fingerprint}|{license_id}|{last_seen_iso}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _check_and_update_clock_guard(fingerprint: str, license_id: str, now_utc: datetime):
    state_path = get_clock_state_path()
    now_iso = now_utc.isoformat()

    if state_path.exists():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            if state.get("license_id") == license_id:
                prev_iso = state.get("last_seen_utc", "")
                expected_sum = _clock_checksum(fingerprint, license_id, prev_iso)
                if state.get("checksum") != expected_sum:
                    return False, "تم اكتشاف تعديل في ملف تتبع الوقت المحلي."
                prev_dt = _parse_iso_utc(prev_iso)
                if now_utc < prev_dt:
                    return False, "توقيت الجهاز أقدم من آخر تشغيل مسجل. اضبط التاريخ والوقت."
        except Exception:
            return False, "تعذر التحقق من سلامة توقيت الجهاز."

    new_state = {
        "license_id": license_id,
        "last_seen_utc": now_iso,
        "checksum": _clock_checksum(fingerprint, license_id, now_iso),
    }
    tmp_path = state_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(new_state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(state_path)
    return True, ""


def verify_license_token(token: str):
    try:
        parts = token.strip().split(".")
        if len(parts) != 2:
            return False, "صيغة مفتاح الترخيص غير صحيحة.", None

        payload_encoded, signature_encoded = parts
        payload_bytes = decode_base64url(payload_encoded)
        signature = decode_base64url(signature_encoded)

        public_key = get_public_key()
        public_key.verify(signature, payload_bytes)

        payload = json.loads(payload_bytes.decode("utf-8"))

        if payload.get("schema_version") != LICENSE_SCHEMA_VERSION:
            return False, "إصدار الترخيص غير مدعوم.", None

        license_type = payload.get("license_type")
        if license_type not in VALID_LICENSE_TYPES:
            return False, "نوع الترخيص غير صحيح.", None

        if payload.get("device_limit") != LICENSE_DEVICE_LIMIT:
            return False, "عدد الأجهزة في الترخيص غير صحيح.", None

        license_id = payload.get("license_id")
        if not license_id or not payload.get("clinic_name") or not payload.get("owner_name"):
            return False, "بيانات الترخيص غير مكتملة.", None

        current_fingerprint = get_device_fingerprint()
        if payload.get("device_fingerprint") != current_fingerprint:
            return False, "هذا الترخيص مخصص لجهاز آخر.", None

        now_utc = datetime.now(timezone.utc)
        clock_ok, clock_msg = _check_and_update_clock_guard(current_fingerprint, license_id, now_utc)
        if not clock_ok:
            return False, clock_msg, payload

        meta = dict(payload)

        if license_type == LICENSE_TYPE_TRIAL:
            expires_at_raw = payload.get("expires_at")
            if not expires_at_raw:
                return False, "مفتاح النسخة التجريبية يفتقد لتاريخ الانتهاء.", None
            expires_at = _parse_iso_utc(expires_at_raw)
            remaining_seconds = (expires_at - now_utc).total_seconds()
            if remaining_seconds <= 0:
                return (
                    False,
                    "انتهت فترة التجربة المجانية (30 يومًا). يرجى إدخال مفتاح التفعيل الدائم.",
                    meta,
                )
            meta["days_remaining"] = max(1, int((remaining_seconds + 86399) // 86400))
            return True, f"نسخة تجريبية صالحة (متبقي {meta['days_remaining']} يوم).", meta

        if license_type == LICENSE_TYPE_PERPETUAL:
            meta["days_remaining"] = None
            return True, "الترخيص الدائم صالح.", meta

        return False, "نوع الترخيص غير مدعوم.", None

    except InvalidSignature:
        return False, "التوقيع الرقمي للترخيص غير صالح.", None
    except Exception as error:
        return False, f"تعذر التحقق من الترخيص: {error}", None


def save_license(token: str):
    valid, message, payload = verify_license_token(token)
    if not valid:
        return False, message

    license_path = get_license_path()
    tmp_path = license_path.with_suffix(".tmp")
    license_data = {"license_key": token.strip()}
    tmp_path.write_text(json.dumps(license_data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(license_path)
    return True, f"تم حفظ الترخيص بنجاح: {message}"


def load_license():
    license_path = get_license_path()
    if not license_path.exists():
        return False, "لم يتم تفعيل البرنامج.", None

    try:
        data = json.loads(license_path.read_text(encoding="utf-8"))
        token = data.get("license_key", "").strip()
        if not token:
            return False, "ملف الترخيص فارغ.", None
        return verify_license_token(token)
    except Exception as error:
        return False, f"تعذر قراءة ملف الترخيص: {error}", None


def is_license_valid() -> bool:
    valid, _, _ = load_license()
    return valid
