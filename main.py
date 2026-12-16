
import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from ui.main_window import MainWindow
from ui.styles import APP_STYLE


def main():

    app = QApplication(sys.argv)

    app.setApplicationName("Ninja Dentist")
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyleSheet(APP_STYLE)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
