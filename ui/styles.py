
APP_STYLE = """
QMainWindow {
    background-color: #F3F6FA;
}

QWidget {
    font-family: "Segoe UI";
    font-size: 10pt;
    color: #24364B;
}

QFrame#Sidebar {
    background-color: #172B46;
    border: none;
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
}

QPushButton#NavButton:hover {
    background-color: #294563;
    color: white;
}

QPushButton#NavButton:checked {
    background-color: #267F8B;
    color: white;
    font-weight: bold;
}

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

QScrollArea {
    border: none;
    background: transparent;
}

QScrollBar:vertical {
    background: #F3F6FA;
    width: 8px;
}

QScrollBar::handle:vertical {
    background: #B9C8D8;
    border-radius: 4px;
}
"""
