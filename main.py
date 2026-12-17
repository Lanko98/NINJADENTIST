import sys
import os
import traceback
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QLockFile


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


def write_error_log(data_directory, stage, error_details):
    try:
        if data_directory is None:
            data_directory = (
                Path(os.environ.get("APPDATA", Path.home()))
                / "NinjaDentist"
            )

        data_directory = Path(data_directory)
        data_directory.mkdir(parents=True, exist_ok=True)

        log_file = data_directory / "startup_error.log"

        with open(log_file, "a", encoding="utf-8") as file:
            file.write("\n" + "=" * 60 + "\n")
            file.write(
                f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            )
            file.write(f"Stage: {stage}\n\n")
            file.write(error_details)
            file.write("\n")

        return str(log_file)

    except Exception:
        return "تعذر إنشاء ملف سجل الأخطاء."


def main():
    app = QApplication(sys.argv)

    app.setApplicationName("Ninja Dentist")
    app.setOrganizationName("Ninja Dentist")
    app.setLayoutDirection(
        __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.LayoutDirection.RightToLeft
    )

    instance_lock = None
    data_directory = None
    current_stage = "بدء تشغيل البرنامج"

    try:
        update_boot_splash("جاري بدء تشغيل Ninja Dentist...")

        current_stage = "تحميل وحدات قاعدة البيانات"
        update_boot_splash("جاري تحميل مكونات البرنامج...")

        from database.db import initialize_database, get_data_directory

        current_stage = "تجهيز مجلد بيانات البرنامج"
        update_boot_splash("جاري تجهيز مجلد البيانات...")

        data_directory = Path(get_data_directory())
        data_directory.mkdir(parents=True, exist_ok=True)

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

        app.aboutToQuit.connect(
            lambda: instance_lock.unlock()
            if instance_lock is not None
            else None
        )

        return app.exec()

    except Exception:
        error_details = traceback.format_exc()

        log_location = write_error_log(
            data_directory,
            current_stage,
            error_details
        )

        close_boot_splash()

        if instance_lock is not None:
            try:
                instance_lock.unlock()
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
