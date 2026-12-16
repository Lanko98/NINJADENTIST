
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QFrame, QLabel, QLineEdit,
    QComboBox, QPushButton, QFormLayout
)
from PySide6.QtCore import Qt

from database.db import save_setting, get_setting


class ClinicSetupPage(QWidget):

    def __init__(self):
        super().__init__()

        self.build_interface()
        self.load_data()

    def build_interface(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(18)

        heading = QLabel("بيانات العيادة")
        heading.setObjectName("PageTitle")

        description = QLabel(
            "أدخل البيانات الأساسية للعيادة. "
            "سيتم حفظها على هذا الجهاز."
        )
        description.setObjectName("Muted")

        main_layout.addWidget(heading)
        main_layout.addWidget(description)

        card = QFrame()
        card.setObjectName("ContentCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(25, 25, 25, 25)
        card_layout.setSpacing(20)

        section_title = QLabel("المعلومات الأساسية")
        section_title.setObjectName("SectionTitle")

        card_layout.addWidget(section_title)

        form = QFormLayout()
        form.setSpacing(16)
        form.setLabelAlignment(Qt.AlignRight)
        form.setFormAlignment(Qt.AlignRight)

        self.clinic_name = QLineEdit()
        self.clinic_name.setPlaceholderText("مثال: عيادة برايتي للأسنان")

        self.phone = QLineEdit()
        self.phone.setPlaceholderText("رقم هاتف العيادة")

        self.address = QLineEdit()
        self.address.setPlaceholderText("عنوان العيادة")

        self.email = QLineEdit()
        self.email.setPlaceholderText("البريد الإلكتروني")

        self.currency = QComboBox()
        self.currency.addItem("الجنيه المصري (EGP)", "EGP")
        self.currency.addItem("الدولار الأمريكي (USD)", "USD")
        self.currency.addItem("الريال السعودي (SAR)", "SAR")
        self.currency.addItem("الدرهم الإماراتي (AED)", "AED")

        fields = [
            ("اسم العيادة *", self.clinic_name),
            ("رقم الهاتف", self.phone),
            ("العنوان", self.address),
            ("البريد الإلكتروني", self.email),
            ("العملة الافتراضية", self.currency),
        ]

        for label, widget in fields:
            widget.setMinimumHeight(38)
            form.addRow(label, widget)

        card_layout.addLayout(form)

        buttons_layout = QHBoxLayout()

        self.save_button = QPushButton("حفظ البيانات")
        self.save_button.setMinimumHeight(42)
        self.save_button.setMinimumWidth(150)
        self.save_button.clicked.connect(self.save_data)

        self.status_label = QLabel("")
        self.status_label.setObjectName("Muted")

        buttons_layout.addWidget(self.save_button)
        buttons_layout.addWidget(self.status_label)
        buttons_layout.addStretch()

        card_layout.addLayout(buttons_layout)

        main_layout.addWidget(card)
        main_layout.addStretch()

    def load_data(self):

        self.clinic_name.setText(
            get_setting("clinic_name")
        )

        self.phone.setText(
            get_setting("clinic_phone")
        )

        self.address.setText(
            get_setting("clinic_address")
        )

        self.email.setText(
            get_setting("clinic_email")
        )

        currency = get_setting("currency", "EGP")

        index = self.currency.findData(currency)

        if index >= 0:
            self.currency.setCurrentIndex(index)

    def save_data(self):

        name = self.clinic_name.text().strip()

        if not name:
            self.status_label.setText(
                "يرجى إدخال اسم العيادة أولاً."
            )
            self.status_label.setStyleSheet(
                "color: #C0392B; font-weight: bold;"
            )
            self.clinic_name.setFocus()
            return

        save_setting("clinic_name", name)
        save_setting("clinic_phone", self.phone.text().strip())
        save_setting("clinic_address", self.address.text().strip())
        save_setting("clinic_email", self.email.text().strip())
        save_setting("currency", self.currency.currentData())

        self.status_label.setText("تم حفظ بيانات العيادة بنجاح.")
        self.status_label.setStyleSheet(
            "color: #16804A; font-weight: bold;"
        )
