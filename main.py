
import sys

from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QSplashScreen,
    QMessageBox,
)

from PySide6.QtCore import (
    Qt,
    QLockFile,
)

from PySide6.QtGui import (
    QPixmap,
    QPainter,
    QColor,
    QFont,
    QLinearGradient,
)

from database.db import (
    initialize_database,
    get_data_directory,
)

from ui.main_window import MainWindow
from ui.styles import APP_STYLE


# =====================================
# CREATE STARTUP SCREEN
# =====================================

def create_splash_screen():

    pixmap = QPixmap(560, 320)
    pixmap.fill(QColor("#172B46"))

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    gradient = QLinearGradient(0, 0, 560, 320)
    gradient.setColorAt(0, QColor("#172B46"))
    gradient.setColorAt(1, QColor("#244765"))

    painter.fillRect(pixmap.rect(), gradient)

    # Main brand

    painter.setPen(QColor("#FFFFFF"))
    painter.setFont(
        QFont("Segoe UI", 27, QFont.Bold)
    )

    painter.drawText(
        0, 95, 560, 55,
        Qt.AlignCenter,
        "NINJA DENTIST"
    )

    # Brand accent line

    painter.setPen(QColor("#36B4B0"))
    painter.setBrush(QColor("#36B4B0"))

    painter.drawRoundedRect(
        220, 165, 120, 4, 2, 2
    )

    # Subtitle

    painter.setPen(QColor("#C7D8E8"))
    painter.setFont(
        QFont("Segoe UI", 11)
    )

    painter.drawText(
        0, 185, 560, 35,
        Qt.AlignCenter,
        "CLINIC MANAGEMENT SYSTEM"
    )

    # Footer

    painter.setPen(QColor("#AFC3D8"))
    painter.setFont(
        QFont("Segoe UI", 9)
    )

    painter.drawText(
        0, 280, 560, 22,
        Qt.AlignCenter,
        "Professional Dental Practice Management"
    )

    painter.end()

    splash = QSplashScreen(pixmap)
    splash.setWindowFlag(Qt.WindowStaysOnTopHint)

    return splash


# =====================================
# START APPLICATION
# =====================================

def main():

    app = QApplication(sys.argv)

    app.setApplicationName("Ninja Dentist")
    app.setOrganizationName("Ninja Dentist")

    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyleSheet(APP_STYLE)

    # =================================
    # SINGLE INSTANCE PROTECTION
    # =================================

    lock_path = get_data_directory() / "ninja_dentist.lock"

    instance_lock = QLockFile(str(lock_path))

    # Do not remove a lock just because startup takes time.
    instance_lock.setStaleLockTime(0)

    if not instance_lock.tryLock(100):

        QMessageBox.information(
            None,
            "Ninja Dentist",
            "توجد نسخة من Ninja Dentist قيد التشغيل بالفعل.\n\n"
            "يرجى استخدام النافذة المفتوحة."
        )

        return 0

    # =================================
    # SHOW SPLASH SCREEN
    # =================================

    splash = create_splash_screen()

    splash.show()

    app.processEvents()

    try:

        # Database initialization

        splash.showMessage(
            "جاري تجهيز قاعدة البيانات...",
            Qt.AlignBottom | Qt.AlignHCenter,
            QColor("#FFFFFF")
        )

        app.processEvents()

        initialize_database()

        # Load application interface

        splash.showMessage(
            "جاري تحميل واجهة البرنامج...",
            Qt.AlignBottom | Qt.AlignHCenter,
            QColor("#FFFFFF")
        )

        app.processEvents()

        window = MainWindow()

        # Show main window

        window.show()

        splash.finish(window)

        # Release lock when application exits

        app.aboutToQuit.connect(
            instance_lock.unlock
        )

        return app.exec()

    except Exception as error:

        splash.close()

        instance_lock.unlock()

        QMessageBox.critical(
            None,
            "خطأ أثناء تشغيل البرنامج",
            "تعذر تشغيل Ninja Dentist.\n\n"
            f"تفاصيل الخطأ:\n{error}"
        )

        return 1


if __name__ == "__main__":
    sys.exit(main())

