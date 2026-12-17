
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QFrame,
    QLabel,
    QComboBox,
    QPushButton,
    QTextEdit,
    QMessageBox,
    QTabWidget,
    QScrollArea,
    QSizePolicy,
)
from PySide6.QtCore import Qt

from database.db import get_connection


class MedicalRecordsPage(QWidget):

    def __init__(self):
        super().__init__()

        self.current_patient_id = None
        self.medical_fields = {}
        self.dental_fields = {}

        self.build_interface()
        self.load_patients()

    # ---------------------------------
    # Interface
    # ---------------------------------

    def build_interface(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(15)

        heading = QLabel("الملف الطبي للمريض")
        heading.setObjectName("PageTitle")
        heading.setWordWrap(True)

        description = QLabel(
            "التاريخ الطبي العام والتاريخ الخاص بالأسنان."
        )
        description.setObjectName("Muted")
        description.setWordWrap(True)

        main_layout.addWidget(heading)
        main_layout.addWidget(description)

        # Patient selection
        patient_card = QFrame()
        patient_card.setObjectName("ContentCard")

        patient_layout = QHBoxLayout(patient_card)
        patient_layout.setContentsMargins(18, 15, 18, 15)
        patient_layout.setSpacing(12)

        patient_label = QLabel("اختر المريض:")
        patient_label.setWordWrap(True)

        self.patient_combo = QComboBox()
        self.patient_combo.setMinimumHeight(40)
        self.patient_combo.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )
        self.patient_combo.currentIndexChanged.connect(
            self.on_patient_changed
        )

        patient_layout.addWidget(patient_label)
        patient_layout.addWidget(self.patient_combo, 1)

        main_layout.addWidget(patient_card)

        # Tabs
        self.tabs = QTabWidget()

        self.tabs.addTab(
            self.create_medical_tab(),
            "التاريخ الطبي العام"
        )

        self.tabs.addTab(
            self.create_dental_tab(),
            "تاريخ الأسنان"
        )

        main_layout.addWidget(self.tabs, 1)

        self.status_label = QLabel(
            "اختر مريضاً لعرض ملفه الطبي."
        )
        self.status_label.setObjectName("Muted")
        self.status_label.setWordWrap(True)

        main_layout.addWidget(self.status_label)

    # ---------------------------------
    # Scroll Area Helper
    # ---------------------------------

    def create_tab_scroll_area(self, content):

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        scroll.setWidget(content)

        return scroll

    # ---------------------------------
    # Medical History Tab
    # ---------------------------------

    def create_medical_tab(self):

        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        card = QFrame()
        card.setObjectName("ContentCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(15)

        form = QFormLayout()
        form.setSpacing(14)
        form.setLabelAlignment(
            Qt.AlignmentFlag.AlignRight
        )
        form.setRowWrapPolicy(
            QFormLayout.RowWrapPolicy.WrapLongRows
        )
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )

        fields = [
            ("chronic_conditions", "الأمراض المزمنة"),
            ("current_medications", "الأدوية الحالية"),
            ("allergies", "الحساسية"),
            ("previous_surgeries", "العمليات السابقة"),
            ("family_history", "التاريخ المرضي للعائلة"),
            ("bleeding_disorders", "اضطرابات النزيف"),
            ("pregnancy_status", "حالة الحمل"),
            ("other_medical_notes", "ملاحظات طبية أخرى"),
        ]

        for key, title in fields:

            editor = QTextEdit()
            editor.setMinimumHeight(90)
            editor.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Minimum
            )
            editor.setPlaceholderText(
                f"اكتب {title} هنا..."
            )

            self.medical_fields[key] = editor
            form.addRow(title, editor)

        card_layout.addLayout(form)

        save_button = QPushButton("حفظ التاريخ الطبي")
        save_button.setMinimumHeight(42)
        save_button.clicked.connect(
            self.save_medical_history
        )

        card_layout.addWidget(save_button)

        layout.addWidget(card)
        layout.addStretch()

        return self.create_tab_scroll_area(page)

    # ---------------------------------
    # Dental History Tab
    # ---------------------------------

    def create_dental_tab(self):

        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        card = QFrame()
        card.setObjectName("ContentCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(15)

        form = QFormLayout()
        form.setSpacing(14)
        form.setLabelAlignment(
            Qt.AlignmentFlag.AlignRight
        )
        form.setRowWrapPolicy(
            QFormLayout.RowWrapPolicy.WrapLongRows
        )
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )

        fields = [
            ("previous_dental_treatments", "علاجات الأسنان السابقة"),
            ("previous_extractions", "حالات الخلع السابقة"),
            ("previous_root_canals", "علاج الجذور السابق"),
            ("previous_implants", "زراعة الأسنان السابقة"),
            ("previous_orthodontics", "تقويم الأسنان السابق"),
            ("dental_habits", "العادات الفموية"),
            (
                "previous_treatment_complications",
                "مضاعفات علاجات سابقة"
            ),
            ("dental_notes", "ملاحظات خاصة بالأسنان"),
        ]

        for key, title in fields:

            editor = QTextEdit()
            editor.setMinimumHeight(90)
            editor.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Minimum
            )
            editor.setPlaceholderText(
                f"اكتب {title} هنا..."
            )

            self.dental_fields[key] = editor
            form.addRow(title, editor)

        card_layout.addLayout(form)

        save_button = QPushButton("حفظ تاريخ الأسنان")
        save_button.setMinimumHeight(42)
        save_button.clicked.connect(
            self.save_dental_history
        )

        card_layout.addWidget(save_button)

        layout.addWidget(card)
        layout.addStretch()

        return self.create_tab_scroll_area(page)

    # ---------------------------------
    # Load Patients
    # ---------------------------------

    def load_patients(self):

        self.patient_combo.blockSignals(True)
        self.patient_combo.clear()

        self.patient_combo.addItem(
            "اختر المريض...",
            None
        )

        with get_connection() as connection:

            patients = connection.execute("""
                SELECT id, patient_code, full_name
                FROM patients
                WHERE is_active = 1
                ORDER BY full_name
            """).fetchall()

        for patient in patients:

            label = (
                f'{patient["patient_code"]} - '
                f'{patient["full_name"]}'
            )

            self.patient_combo.addItem(
                label,
                patient["id"]
            )

        self.patient_combo.blockSignals(False)

        self.on_patient_changed(
            self.patient_combo.currentIndex()
        )

    # ---------------------------------
    # Patient Changed
    # ---------------------------------

    def on_patient_changed(self, index):

        self.current_patient_id = (
            self.patient_combo.currentData()
        )

        self.clear_fields()

        if self.current_patient_id is None:

            self.status_label.setText(
                "اختر مريضاً لعرض ملفه الطبي."
            )

            return

        self.load_medical_history()
        self.load_dental_history()

        self.status_label.setText(
            "تم تحميل الملف الطبي للمريض المحدد."
        )

    # ---------------------------------
    # Clear Fields
    # ---------------------------------

    def clear_fields(self):

        for editor in self.medical_fields.values():
            editor.clear()

        for editor in self.dental_fields.values():
            editor.clear()

    # ---------------------------------
    # Load Medical History
    # ---------------------------------

    def load_medical_history(self):

        if self.current_patient_id is None:
            return

        with get_connection() as connection:

            record = connection.execute("""
                SELECT *
                FROM patient_medical_history
                WHERE patient_id = ?
            """, (self.current_patient_id,)).fetchone()

        if not record:
            return

        for key, editor in self.medical_fields.items():
            editor.setPlainText(record[key] or "")

    # ---------------------------------
    # Load Dental History
    # ---------------------------------

    def load_dental_history(self):

        if self.current_patient_id is None:
            return

        with get_connection() as connection:

            record = connection.execute("""
                SELECT *
                FROM patient_dental_history
                WHERE patient_id = ?
            """, (self.current_patient_id,)).fetchone()

        if not record:
            return

        for key, editor in self.dental_fields.items():
            editor.setPlainText(record[key] or "")

    # ---------------------------------
    # Save Medical History
    # ---------------------------------

    def save_medical_history(self):

        if self.current_patient_id is None:

            QMessageBox.warning(
                self,
                "تنبيه",
                "يجب اختيار مريض أولاً."
            )
            return

        fields = list(self.medical_fields.keys())

        values = [
            self.medical_fields[key].toPlainText().strip()
            for key in fields
        ]

        columns = ", ".join(fields)
        placeholders = ", ".join(["?"] * len(fields))

        updates = ", ".join(
            f"{key} = excluded.{key}"
            for key in fields
        )

        sql = f"""
            INSERT INTO patient_medical_history (
                patient_id,
                {columns}
            )
            VALUES (?, {placeholders})

            ON CONFLICT(patient_id)
            DO UPDATE SET
                {updates},
                updated_at = CURRENT_TIMESTAMP
        """

        with get_connection() as connection:

            connection.execute(
                sql,
                [self.current_patient_id, *values]
            )

            connection.execute("""
                INSERT INTO audit_log (
                    action,
                    module,
                    record_id,
                    details
                )
                VALUES (?, ?, ?, ?)
            """, (
                "UPDATE",
                "MEDICAL_HISTORY",
                self.current_patient_id,
                "Medical history saved"
            ))

            connection.commit()

        QMessageBox.information(
            self,
            "تم الحفظ",
            "تم حفظ التاريخ الطبي العام بنجاح."
        )

    # ---------------------------------
    # Save Dental History
    # ---------------------------------

    def save_dental_history(self):

        if self.current_patient_id is None:

            QMessageBox.warning(
                self,
                "تنبيه",
                "يجب اختيار مريض أولاً."
            )
            return

        fields = list(self.dental_fields.keys())

        values = [
            self.dental_fields[key].toPlainText().strip()
            for key in fields
        ]

        columns = ", ".join(fields)
        placeholders = ", ".join(["?"] * len(fields))

        updates = ", ".join(
            f"{key} = excluded.{key}"
            for key in fields
        )

        sql = f"""
            INSERT INTO patient_dental_history (
                patient_id,
                {columns}
            )
            VALUES (?, {placeholders})

            ON CONFLICT(patient_id)
            DO UPDATE SET
                {updates},
                updated_at = CURRENT_TIMESTAMP
        """

        with get_connection() as connection:

            connection.execute(
                sql,
                [self.current_patient_id, *values]
            )

            connection.execute("""
                INSERT INTO audit_log (
                    action,
                    module,
                    record_id,
                    details
                )
                VALUES (?, ?, ?, ?)
            """, (
                "UPDATE",
                "DENTAL_HISTORY",
                self.current_patient_id,
                "Dental history saved"
            ))

            connection.commit()

        QMessageBox.information(
            self,
            "تم الحفظ",
            "تم حفظ تاريخ الأسنان بنجاح."
        )
