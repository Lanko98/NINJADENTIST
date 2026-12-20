import faulthandler
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QLockFile, Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from licensing.device import get_device_fingerprint
from licensing.license_manager import load_license, save_license


def update_boot_splash(message):
    """Update the PyInstaller bootloader splash when available."""
    try:
        import pyi_splash
        pyi_splash.update_text(message)
    except Exception:
        pass


def close_boot_splash():
    """Close the PyInstaller splash safely."""
    try:
        import pyi_splash
        pyi_splash.close()
    except Exception:
        pass


def get_fallback_data_directory():
    app_data = os.environ.get("APPDATA")
    if app_data:
        return Path(app_data) / "NinjaDentist"
    return Path.home() / "NinjaDentist"


def write_error_log(data_directory, stage, error_details):
    try:
        target_dir = Path(data_directory) if data_directory else get_fallback_data_directory()
        target_dir.mkdir(parents=True, exist_ok=True)

        log_file = target_dir / "startup_error.log"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with open(log_file, "a", encoding="utf-8") as file:
            file.write("\n" + "=" * 60 + "\n")
            file.write(f"Date: {timestamp}\n")
            file.write(f"Stage: {stage}\n\n")
            file.write(error_details)
            file.write("\n")

        return str(log_file)
    except Exception:
        return "تعذر إنشاء ملف سجل الأخطاء."


def enable_crash_dump(data_directory):
    try:
        target_dir = Path(data_directory) if data_directory else get_fallback_data_directory()
        target_dir.mkdir(parents=True, exist_ok=True)
        crash_file = open(target_dir / "crash_dump.log", "a", encoding="utf-8")
        faulthandler.enable(file=crash_file, all_threads=True)
        return crash_file
    except Exception:
        return None


def release_lock(instance_lock):
    if instance_lock is None:
        return
    try:
        if instance_lock.isLocked():
            instance_lock.unlock()
    except Exception:
        pass


class ActivationDialog(QDialog):
    def __init__(self, reason: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("تفعيل Ninja Dentist")
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"حالة الترخيص: {reason}"))

        try:
            fp = get_device_fingerprint()
        except Exception as exc:
            fp = f"تعذر قراءة البصمة: {exc}"

        fp_box = QPlainTextEdit(fp)
        fp_box.setReadOnly(True)
        fp_box.setMaximumHeight(60)
        layout.addWidget(QLabel("أرسل بصمة الجهاز التالية للحصول على مفتاح التفعيل:"))
        layout.addWidget(fp_box)

        self.token_input = QPlainTextEdit()
        self.token_input.setPlaceholderText("الصق مفتاح الترخيص هنا...")
        layout.addWidget(QLabel("مفتاح الترخيص:"))
        layout.addWidget(self.token_input)

        self.status_label = QLabel("")
        layout.addWidget(self.status_label)

        btns = QHBoxLayout()
        activate_btn = QPushButton("تفعيل")
        cancel_btn = QPushButton("خروج")
        activate_btn.clicked.connect(self._on_activate)
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(activate_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

    def _on_activate(self):
        token = self.token_input.toPlainText().strip()
        ok, msg = save_license(token)
        self.status_label.setText(msg)
        if ok:
            self.accept()


def ensure_licensed() -> bool:
    valid, message, _ = load_license()
    if valid:
        return True
    close_boot_splash()
    dialog = ActivationDialog(message)
    return dialog.exec() == QDialog.DialogCode.Accepted


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Ninja Dentist")
    app.setOrganizationName("Ninja Dentist")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

    instance_lock = None
    data_directory = None
    crash_file = None
    current_stage = "بدء تشغيل البرنامج"

    try:
        update_boot_splash("جاري بدء تشغيل Ninja Dentist...")

        current_stage = "تحميل وحدات قاعدة البيانات"
        update_boot_splash("جاري تحميل مكونات البرنامج...")

        from database.db import get_data_directory, initialize_database

        current_stage = "تجهيز مجلد بيانات البرنامج"
        update_boot_splash("جاري تجهيز مجلد البيانات...")

        data_directory = Path(get_data_directory())
        data_directory.mkdir(parents=True, exist_ok=True)
        crash_file = enable_crash_dump(data_directory)

        current_stage = "التحقق من تشغيل نسخة أخرى"
        update_boot_splash("جاري التحقق من حالة البرنامج...")

        lock_path = data_directory / "ninja_dentist.lock"
        instance_lock = QLockFile(str(lock_path))
        instance_lock.setStaleLockTime(0)

        if not instance_lock.tryLock(100):
            close_boot_splash()
            QMessageBox.information(
                None,
                "Ninja Dentist",
                "توجد نسخة من Ninja Dentist قيد التشغيل بالفعل.\n\n"
                "يرجى استخدام النافذة المفتوحة."
            )
            return 0

        current_stage = "تهيئة قاعدة البيانات"
        update_boot_splash("جاري تجهيز قاعدة البيانات...")

        initialize_database()

        current_stage = "التحقق من الترخيص"
        update_boot_splash("جاري التحقق من الترخيص...")

        if not ensure_licensed():
            release_lock(instance_lock)
            if crash_file is not None:
                try:
                    crash_file.close()
                except Exception:
                    pass
            return 0

        current_stage = "تحميل تنسيقات الواجهة"
        update_boot_splash("جاري تحميل تصميم البرنامج...")

        from ui.styles import APP_STYLE
        app.setStyleSheet(APP_STYLE)

        current_stage = "تحميل وحدات الواجهة الرئيسية"
        update_boot_splash("جاري تحميل مكونات الواجهة...")

        from ui.main_window import MainWindow

        current_stage = "إنشاء الواجهة الرئيسية"
        update_boot_splash("جاري إنشاء الواجهة الرئيسية...")

        window = MainWindow()

        current_stage = "عرض الواجهة الرئيسية"
        update_boot_splash("اكتمل التحميل، جاري فتح البرنامج...")

        window.show()
        app.processEvents()

        close_boot_splash()

        def cleanup():
            release_lock(instance_lock)
            if crash_file is not None:
                try:
                    crash_file.close()
                except Exception:
                    pass

        app.aboutToQuit.connect(cleanup)

        exit_code = app.exec()
        cleanup()
        return exit_code

    except Exception:
        error_details = traceback.format_exc()
        log_location = write_error_log(
            data_directory,
            current_stage,
            error_details
        )

        close_boot_splash()
        release_lock(instance_lock)

        if crash_file is not None:
            try:
                crash_file.close()
            except Exception:
                pass

        QMessageBox.critical(
            None,
            "تعذر تشغيل Ninja Dentist",
            "حدث خطأ أثناء تشغيل البرنامج.\n\n"
            f"مرحلة الخطأ:\n{current_stage}\n\n"
            "تفاصيل الخطأ:\n"
            f"{error_details}\n\n"
            "تم حفظ سجل الأخطاء في:\n"
            f"{log_location}"
        )

        return 1


if __name__ == "__main__":
    sys.exit(main())
