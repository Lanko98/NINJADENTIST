APP_STYLE = """
/* ==============================
   GENERAL
================================= */

QMainWindow {
    background-color: #F3F6FA;
}

QWidget {
    font-family: "Segoe UI";
    font-size: 10pt;
    color: #24364B;
}

/* ==============================
   SIDEBAR
================================= */

QFrame#Sidebar {
    background-color: #172B46;
    border: none;
}

QFrame#Sidebar QWidget {
    background-color: transparent;
    color: #DCE6F0;
}

QLabel#Brand {
    color: #FFFFFF;
    font-size: 19pt;
    font-weight: bold;
}

QLabel#BrandSubtitle {
    color: #AFC3D8;
    font-size: 9pt;
}

QPushButton#NavButton {
    color: #DCE6F0;
    background-color: transparent;
    border: none;
    text-align: left;
    padding: 12px 15px;
    border-radius: 7px;
    font-size: 10pt;
    min-height: 22px;
}

QPushButton#NavButton:hover {
    background-color: #294563;
    color: #FFFFFF;
}

QPushButton#NavButton:checked {
    background-color: #267F8B;
    color: #FFFFFF;
    font-weight: bold;
}

QPushButton#NavButton:checked:hover {
    background-color: #2C929F;
    color: #FFFFFF;
}

/* ==============================
   TOP BAR
================================= */

QFrame#TopBar {
    background-color: white;
    border-bottom: 1px solid #E1E7EE;
}

QLabel#PageTitle {
    font-size: 19pt;
    font-weight: bold;
    color: #172B46;
}

QLabel#Muted {
    color: #75869A;
}

/* ==============================
   CARDS
================================= */

QFrame#StatCard {
    background-color: white;
    border: 1px solid #E5EAF0;
    border-radius: 12px;
}

QLabel#StatTitle {
    color: #75869A;
    font-size: 10pt;
}

QLabel#StatValue {
    color: #172B46;
    font-size: 23pt;
    font-weight: bold;
}

QFrame#ContentCard {
    background-color: white;
    border: 1px solid #E5EAF0;
    border-radius: 12px;
}

QLabel#SectionTitle {
    color: #172B46;
    font-size: 13pt;
    font-weight: bold;
}

QLabel#Placeholder {
    color: #75869A;
    font-size: 11pt;
}

/* ==============================
   INPUT FIELDS
================================= */

QLineEdit,
QComboBox,
QDateEdit,
QTimeEdit,
QDateTimeEdit,
QSpinBox,
QDoubleSpinBox {
    background-color: white;
    color: #24364B;
    border: 1px solid #C9D4E0;
    border-radius: 6px;
    padding: 7px 10px;
    min-height: 30px;
    selection-background-color: #267F8B;
    selection-color: white;
}

QLineEdit:focus,
QComboBox:focus,
QDateEdit:focus,
QTimeEdit:focus,
QDateTimeEdit:focus,
QSpinBox:focus,
QDoubleSpinBox:focus {
    border: 2px solid #267F8B;
    background-color: #FFFFFF;
}

QLineEdit:disabled,
QComboBox:disabled,
QDateEdit:disabled,
QTimeEdit:disabled,
QSpinBox:disabled,
QDoubleSpinBox:disabled {
    background-color: #EDF1F5;
    color: #8998A8;
}

/* ==============================
   MULTI-LINE TEXT
================================= */

QTextEdit,
QPlainTextEdit {
    background-color: white;
    color: #24364B;
    border: 1px solid #C9D4E0;
    border-radius: 7px;
    padding: 9px;
    selection-background-color: #267F8B;
    selection-color: white;
}

QTextEdit:focus,
QPlainTextEdit:focus {
    border: 2px solid #267F8B;
}

/* ==============================
   COMBO BOX
================================= */

QComboBox {
    padding-right: 12px;
}

QComboBox QAbstractItemView {
    background-color: white;
    color: #24364B;
    border: 1px solid #C9D4E0;
    selection-background-color: #267F8B;
    selection-color: white;
    padding: 5px;
    outline: none;
}

/* ==============================
   BUTTONS
================================= */

QPushButton {
    background-color: #267F8B;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 9px 17px;
    min-height: 22px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #1E6973;
}

QPushButton:pressed {
    background-color: #174F57;
}

QPushButton:disabled {
    background-color: #B9C8D8;
    color: #EDF1F5;
}

/* ==============================
   TABLES
================================= */

QTableWidget,
QTableView {
    background-color: white;
    alternate-background-color: #F5F8FB;
    border: 1px solid #E1E7EE;
    border-radius: 7px;
    gridline-color: #E8EDF2;
    selection-background-color: #D9EEF0;
    selection-color: #172B46;
}

QTableWidget::item,
QTableView::item {
    padding: 7px;
}

QHeaderView::section {
    background-color: #EAF0F5;
    color: #172B46;
    padding: 9px 7px;
    border: none;
    border-bottom: 1px solid #D5DEE8;
    font-weight: bold;
}

/* ==============================
   CHECKBOX
================================= */

QCheckBox {
    spacing: 8px;
    min-height: 25px;
}

/* ==============================
   GROUP BOX
================================= */

QGroupBox {
    background-color: white;
    color: #24364B;
    border: 1px solid #DCE4EC;
    border-radius: 8px;
    margin-top: 14px;
    padding: 14px 10px 10px 10px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top right;
    padding: 0 8px;
    color: #267F8B;
}

/* ==============================
   SCROLL AREAS
================================= */

QScrollArea {
    border: none;
    background: transparent;
}

QScrollBar:vertical {
    background: #F3F6FA;
    width: 10px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #B9C8D8;
    border-radius: 4px;
    min-height: 25px;
}

QScrollBar:horizontal {
    background: #F3F6FA;
    height: 10px;
}

QScrollBar::handle:horizontal {
    background: #B9C8D8;
    border-radius: 4px;
    min-width: 25px;
}

/* ==============================
   TOOLTIP
================================= */

QToolTip {
    background-color: #172B46;
    color: white;
    border: 1px solid #267F8B;
    padding: 6px;
}
"""
