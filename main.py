
import sys
import os
import traceback
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QApplication,
    QSplashScreen,
    QMessageBox,
)

from PySide6.QtCore import (
    Qt,
    QLockFile,
    QRect,
)

from PySide6.QtGui import (
    QPixmap,
    QPainter,
    QColor,
    QFont,
    QLinearGradient,
)


# -----------------------------------------
# Error Logging
# -----------------------------------------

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
            file.write("\n")
            file.write("=" * 60)
            file.write("\n")
            file.write(
                f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            )
            file.write(f"Stage: {stage}\n\n")
            file.write(error_details)
            file.write("\n")

        return str(log_file)

    except Exception:
        return "تعذر إنشاء ملف سجل الأخطاء."


# -----------------------------------------
# Splash Screen
# -----------------------------------------

def create_splash_screen():

    pixmap = QPixmap(560, 320)
    pixmap.fill(QColor("#172B46"))

    painter = QPainter(pixmap)

    painter.setRenderHint(
        QPainter.RenderHint.Antialiasing
    )

    gradient = QLinearGradient(0.0, 0.0, 560.0, 320.0)
    gradient.setColorAt(0.0, QColor("#172B46"))
    gradient.setColorAt(1.0, QColor("#244765"))

    painter.fillRect(pixmap.rect(), gradient)

    title_font = QFont("Segoe UI", 27)
    title_font.setBold(True)

    painter.setFont(title_font)
    painter.setPen(QColor("#FFFFFF"))

    painter.drawText(
        QRect(0, 65, 560, 65),
        Qt.AlignmentFlag.AlignCenter,
        "NINJA DENTIST"
    )

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#36B4B0"))

    painter.drawRoundedRect(
        QRect(220, 150, 120, 4),
        2.0,
        2.0
    )

    subtitle_font = QFont("Segoe UI", 11)
    painter.setFont(subtitle_font)
    painter.setPen(QColor("#C7D8E8"))

    painter.drawText(
        QRect(0, 165, 560, 45),
        Qt.AlignmentFlag.AlignCenter,
        "CLINIC MANAGEMENT SYSTEM"
    )

    footer_font = QFont("Segoe UI", 9)
    painter.setFont(footer_font)
    painter.setPen(QColor("#AFC3D8"))

    painter.drawText(
        QRect(0, 265, 560, 30),
        Qt.AlignmentFlag.AlignCenter,
        "Professional Dental Practice Management"
    )

    painter.end()

    splash = QSplashScreen(pixmap)

    splash.setWindowFlag(
        Qt.WindowType.WindowStaysOnTopHint
    )

    return splash


# -----------------------------------------
# Update Splash Message
# -----------------------------------------

def update_splash(splash, message):

    splash.showMessage(
        message,
        Qt.AlignmentFlag.AlignBottom
        | Qt.AlignmentFlag.AlignHCenter,
        QColor("#FFFFFF")
    )

    QApplication.processEvents()


# -----------------------------------------
# Main Application
# -----------------------------------------

def main():

    app = QApplication(sys.argv)

    app.setApplicationName("Ninja Dentist")
    app.setOrganizationName("Ninja Dentist")

    app.setLayoutDirection(
        Qt.LayoutDirection.RightToLeft
    )

    instance_lock = None
    splash = None
    window = None
    data_directory = None

    current_stage = "بدء تشغيل البرنامج"

    try:

        # ---------------------------------
        # Stage 1: Show Splash Immediately
        # ---------------------------------

        current_stage = "عرض شاشة البداية"

        splash = create_splash_screen()
        splash.show()

        update_splash(
            splash,
            "جاري بدء تشغيل البرنامج..."
        )

        # ---------------------------------
        # Stage 2: Import Database Module
        # ---------------------------------

        current_stage = "تحميل وحدات قاعدة البيانات"

        update_splash(
            splash,
            "جاري تحميل مكونات البرنامج..."
        )

        from database.db import (
            initialize_database,
            get_data_directory,
        )

        # ---------------------------------
        # Stage 3: Prepare Data Directory
        # ---------------------------------

        current_stage = "تجهيز مجلد بيانات البرنامج"

        update_splash(
            splash,
            "جاري تجهيز مجلد البيانات..."
        )

        data_directory = Path(get_data_directory())

        data_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        # ---------------------------------
        # Stage 4: Single Instance Lock
        # ---------------------------------

        current_stage = "التحقق من تشغيل نسخة أخرى"

        lock_path = data_directory / "ninja_dentist.lock"

        instance_lock = QLockFile(str(lock_path))
        instance_lock.setStaleLockTime(0)

        if not instance_lock.tryLock(100):

            splash.close()
            splash = None

            QMessageBox.information(
                None,
                "Ninja Dentist",
                "توجد نسخة من Ninja Dentist قيد التشغيل بالفعل.\n\n"
                "يرجى استخدام النافذة المفتوحة."
            )

            return 0

        # ---------------------------------
        # Stage 5: Initialize Database
        # ---------------------------------

        current_stage = "تهيئة قاعدة البيانات"

        update_splash(
            splash,
            "جاري تجهيز قاعدة البيانات..."
        )

        initialize_database()

        update_splash(
            splash,
            "تم تجهيز قاعدة البيانات بنجاح"
        )

        # ---------------------------------
        # Stage 6: Load Main Window Module
        # ---------------------------------

        current_stage = "تحميل وحدات الواجهة الرئيسية"

        update_splash(
            splash,
            "جاري تحميل مكونات الواجهة..."
        )

        from ui.styles import APP_STYLE

        app.setStyleSheet(APP_STYLE)

        from ui.main_window import MainWindow

        # ---------------------------------
        # Stage 7: Create Main Window
        # ---------------------------------

        current_stage = "إنشاء الواجهة الرئيسية"

        update_splash(
            splash,
            "جاري إنشاء الواجهة الرئيسية..."
        )

        window = MainWindow()

        # ---------------------------------
        # Stage 8: Show Main Window
        # ---------------------------------

        current_stage = "عرض الواجهة الرئيسية"

        update_splash(
            splash,
            "اكتمل التحميل، جاري فتح البرنامج..."
        )

        window.show()

        # Give Qt time to display the main window.
        app.processEvents()

        # Close splash only after the main window is shown.
        splash.finish(window)
        splash = None

        app.processEvents()

        # ---------------------------------
        # Stage 9: Start Event Loop
        # ---------------------------------

        current_stage = "تشغيل البرنامج"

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

        if splash is not None:
            splash.close()

        if instance_lock is not None:
            instance_lock.unlock()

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


# -----------------------------------------
# Application Entry Point
# -----------------------------------------

if __name__ == "__main__":

    sys.exit(main())
