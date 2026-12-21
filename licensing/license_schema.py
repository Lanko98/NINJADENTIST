"""License constants and schema for Ninja Dentist."""

LICENSE_SCHEMA_VERSION = 1

LICENSE_TYPE_TRIAL = "trial"
LICENSE_TYPE_PERPETUAL = "perpetual"
VALID_LICENSE_TYPES = (LICENSE_TYPE_TRIAL, LICENSE_TYPE_PERPETUAL)

LICENSE_DEVICE_LIMIT = 1

# ضع المفتاح العام الناتج من license_tools/generate_keys.py هنا.
# لا تضع المفتاح الخاص في هذا الملف مطلقًا.
PUBLIC_KEY_B64 = "kO3oMVgxtjzGpZv1pJX5MbEj1px/am/vUqGLGCUXnQE="
