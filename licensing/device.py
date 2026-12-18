"""Device fingerprint generation for Windows."""

import hashlib
import platform


APP_NAMESPACE = "NINJADENTIST-LICENSE-V1"


def get_machine_guid():
    if platform.system() != "Windows":
        raise RuntimeError(
            "Device fingerprint is currently supported on Windows only."
        )

    import winreg

    registry_path = r"SOFTWARE\Microsoft\Cryptography"

    with winreg.OpenKey(
        winreg.HKEY_LOCAL_MACHINE,
        registry_path
    ) as key:
        machine_guid, _ = winreg.QueryValueEx(
            key,
            "MachineGuid"
        )

    if not machine_guid:
        raise RuntimeError("Unable to read Windows MachineGuid.")

    return str(machine_guid).strip()


def get_device_fingerprint():
    machine_guid = get_machine_guid()

    raw_value = (
        APP_NAMESPACE
        + "|"
        + machine_guid
    )

    fingerprint = hashlib.sha256(
        raw_value.encode("utf-8")
    ).hexdigest().upper()

    return "-".join(
        fingerprint[i:i + 8]
        for i in range(0, 32, 8)
    )


if __name__ == "__main__":
    print("Ninja Dentist Device Fingerprint")
    print("--------------------------------")
    print(get_device_fingerprint())
