
from datetime import date

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QFrame, QLabel, QLineEdit, QComboBox,
    QPushButton, QTableWidget, QTableWidgetItem,
    QMessageBox, QHeaderView, QScrollArea,
    QSizePolicy
)
from PySide6.QtCore import Qt

from database.db import get_connection


class PatientsPage(QWidget):

    def __init__(self):
        super().__init__()

        self.current_patient_id = None

        self.build_interface()
        self.load_patients()

    def build_interface(self):

        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(0, 0, 0, 0)

        self.page_scroll = QScrollArea()
        self.page_scroll.setWidgetResizable(True)
        self.page_scroll.setFrameShape(QFrame.NoFrame)
        self.page_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.page_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        content = QWidget()
        main_layout = QVBoxLayout(content)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(15)

        heading = QLabel("إدارة المرضى")
        heading.setObjectName("PageTitle")
        heading.setWordWrap(True)

        description = QLabel(
            "تسجيل ملفات المرضى والبحث فيها وتحديث بياناتها."
        )
        description.setObjectName("Muted")
        description.setWordWrap(True)

        main_layout.addWidget(heading)
        main_layout.addWidget(description)

        # Search area
        search_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "ابحث بالاسم أو رقم الملف أو رقم الهاتف..."
        )
        self.search_input.setMinimumHeight(40)
        self.search_input.textChanged.connect(self.load_patients)

        search_layout.addWidget(self.search_input)
        main_layout.addLayout(search_layout)

        # Patient form
        form_card = QFrame()
        form_card.setObjectName("ContentCard")

        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(20, 18, 20, 18)
        form_layout.setSpacing(12)

        form_title = QLabel("بيانات المريض")
        form_title.setObjectName("SectionTitle")
        form_title.setWordWrap(True)

        form_layout.addWidget(form_title)

        fields_layout = QFormLayout()
        fields_layout.setSpacing(12)
        fields_layout.setLabelAlignment(
            Qt.AlignmentFlag.AlignRight
        )
        fields_layout.setRowWrapPolicy(
            QFormLayout.RowWrapPolicy.WrapLongRows
        )
        fields_layout.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )

        self.patient_code = QLineEdit()
        self.patient_code.setReadOnly(True)
        self.patient_code.setPlaceholderText(
            "يُنشأ تلقائياً عند الحفظ"
        )

        self.full_name = QLineEdit()
        self.full_name.setPlaceholderText("اسم المريض بالكامل")

        self.phone = QLineEdit()
        self.phone.setPlaceholderText("رقم الهاتف")

        self.gender = QComboBox()
        self.gender.addItem("غير محدد", "")
        self.gender.addItem("ذكر", "ذكر")
        self.gender.addItem("أنثى", "أنثى")

        self.date_of_birth = QLineEdit()
        self.date_of_birth.setPlaceholderText("YYYY-MM-DD")

        self.address = QLineEdit()
        self.address.setPlaceholderText("العنوان")

        self.notes = QLineEdit()
        self.notes.setPlaceholderText("ملاحظات إضافية")

        fields_layout.addRow("رقم الملف", self.patient_code)
        fields_layout.addRow("اسم المريض *", self.full_name)
        fields_layout.addRow("رقم الهاتف", self.phone)
        fields_layout.addRow("النوع", self.gender)
        fields_layout.addRow("تاريخ الميلاد", self.date_of_birth)
        fields_layout.addRow("العنوان", self.address)
        fields_layout.addRow("ملاحظات", self.notes)

        form_layout.addLayout(fields_layout)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(8)

        self.save_button = QPushButton("حفظ المريض")
        self.save_button.setMinimumHeight(40)
        self.save_button.clicked.connect(self.save_patient)

        self.new_button = QPushButton("مريض جديد")
        self.new_button.setMinimumHeight(40)
        self.new_button.clicked.connect(self.clear_form)

        self.archive_button = QPushButton("إيقاف الملف")
        self.archive_button.setMinimumHeight(40)
        self.archive_button.clicked.connect(self.archive_patient)
        self.archive_button.setEnabled(False)

        buttons_layout.addWidget(self.save_button)
        buttons_layout.addWidget(self.new_button)
        buttons_layout.addWidget(self.archive_button)
        buttons_layout.addStretch()

        form_layout.addLayout(buttons_layout)
        main_layout.addWidget(form_card)

        # Patients table
        table_card = QFrame()
        table_card.setObjectName("ContentCard")

        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(15, 15, 15, 15)
        table_layout.setSpacing(10)

        table_title = QLabel("سجل المرضى")
        table_title.setObjectName("SectionTitle")
        table_title.setWordWrap(True)

        table_layout.addWidget(table_title)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "رقم الملف",
            "اسم المريض",
            "رقم الهاتف",
            "النوع",
            "تاريخ التسجيل"
        ])

        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(True)
        self.table.setMinimumHeight(300)
        self.table.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        header.setMinimumHeight(55)
        header.setDefaultAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        header.setTextElideMode(
            Qt.TextElideMode.ElideNone
        )

        self.table.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table.cellDoubleClicked.connect(
            self.select_patient
        )

        table_layout.addWidget(self.table)
        main_layout.addWidget(table_card)

        main_layout.addStretch()

        self.page_scroll.setWidget(content)
        page_layout.addWidget(self.page_scroll)

    def load_patients(self):

        keyword = self.search_input.text().strip()

        with get_connection() as connection:

            rows = connection.execute("""
                SELECT
                    id,
                    patient_code,
                    full_name,
                    phone,
                    gender,
                    created_at
                FROM patients
                WHERE is_active = 1
                AND (
                    patient_code LIKE ?
                    OR full_name LIKE ?
                    OR phone LIKE ?
                )
                ORDER BY id DESC
            """, (
                f"%{keyword}%",
                f"%{keyword}%",
                f"%{keyword}%"
            )).fetchall()

        self.table.setRowCount(0)

        for row_index, patient in enumerate(rows):

            self.table.insertRow(row_index)

            values = [
                patient["patient_code"],
                patient["full_name"],
                patient["phone"] or "",
                patient["gender"] or "",
                patient["created_at"] or ""
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                self.table.setItem(
                    row_index,
                    column,
                    item
                )

            self.table.item(
                row_index, 0
            ).setData(
                Qt.ItemDataRole.UserRole,
                patient["id"]
            )

    def select_patient(self, row, column):

        item = self.table.item(row, 0)

        if not item:
            return

        patient_id = item.data(Qt.ItemDataRole.UserRole)

        with get_connection() as connection:

            patient = connection.execute("""
                SELECT *
                FROM patients
                WHERE id = ?
            """, (patient_id,)).fetchone()

        if not patient:
            return

        self.current_patient_id = patient["id"]

        self.patient_code.setText(patient["patient_code"])
        self.full_name.setText(patient["full_name"])
        self.phone.setText(patient["phone"] or "")

        gender_index = self.gender.findData(
            patient["gender"] or ""
        )
        self.gender.setCurrentIndex(max(0, gender_index))

        self.date_of_birth.setText(
            patient["date_of_birth"] or ""
        )
        self.address.setText(patient["address"] or "")
        self.notes.setText(patient["notes"] or "")

        self.save_button.setText("تحديث البيانات")
        self.archive_button.setEnabled(True)

    def save_patient(self):

        name = self.full_name.text().strip()

        if not name:
            QMessageBox.warning(
                self,
                "بيانات ناقصة",
                "يرجى إدخال اسم المريض."
            )
            self.full_name.setFocus()
            return

        dob = self.date_of_birth.text().strip()

        if dob:
            try:
                date.fromisoformat(dob)
            except ValueError:
                QMessageBox.warning(
                    self,
                    "تاريخ غير صحيح",
                    "اكتب تاريخ الميلاد بالصيغة YYYY-MM-DD."
                )
                self.date_of_birth.setFocus()
                return

        values = (
            name,
            self.phone.text().strip(),
            self.gender.currentData(),
            dob,
            self.address.text().strip(),
            self.notes.text().strip()
        )

        with get_connection() as connection:

            if self.current_patient_id is None:

                next_id = connection.execute("""
                    SELECT COALESCE(MAX(id), 0) + 1
                    FROM patients
                """).fetchone()[0]

                patient_code = f"PAT-{next_id:06d}"

                connection.execute("""
                    INSERT INTO patients (
                        patient_code,
                        full_name,
                        phone,
                        gender,
                        date_of_birth,
                        address,
                        notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (patient_code, *values))

                new_id = connection.execute(
                    "SELECT last_insert_rowid()"
                ).fetchone()[0]

                connection.execute("""
                    INSERT INTO audit_log (
                        action, module, record_id, details
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    "CREATE",
                    "PATIENTS",
                    new_id,
                    "New patient record created"
                ))

                message = "تم تسجيل المريض بنجاح."

            else:

                connection.execute("""
                    UPDATE patients
                    SET
                        full_name = ?,
                        phone = ?,
                        gender = ?,
                        date_of_birth = ?,
                        address = ?,
                        notes = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (*values, self.current_patient_id))

                connection.execute("""
                    INSERT INTO audit_log (
                        action, module, record_id, details
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    "UPDATE",
                    "PATIENTS",
                    self.current_patient_id,
                    "Patient record updated"
                ))

                message = "تم تحديث بيانات المريض."

            connection.commit()

        QMessageBox.information(
            self,
            "تم الحفظ",
            message
        )

        self.clear_form()
        self.load_patients()

    def archive_patient(self):

        if self.current_patient_id is None:
            return

        answer = QMessageBox.question(
            self,
            "تأكيد إيقاف الملف",
            "هل تريد إيقاف هذا الملف؟ لن يتم حذف بياناته."
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        with get_connection() as connection:

            connection.execute("""
                UPDATE patients
                SET
                    is_active = 0,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (self.current_patient_id,))

            connection.execute("""
                INSERT INTO audit_log (
                    action, module, record_id, details
                )
                VALUES (?, ?, ?, ?)
            """, (
                "ARCHIVE",
                "PATIENTS",
                self.current_patient_id,
                "Patient record archived"
            ))

            connection.commit()

        QMessageBox.information(
            self,
            "تم",
            "تم إيقاف ملف المريض دون حذف بياناته."
        )

        self.clear_form()
        self.load_patients()

    def clear_form(self):

        self.current_patient_id = None

        self.patient_code.clear()
        self.full_name.clear()
        self.phone.clear()
        self.gender.setCurrentIndex(0)
        self.date_of_birth.clear()
        self.address.clear()
        self.notes.clear()

        self.save_button.setText("حفظ المريض")
        self.archive_button.setEnabled(False)

        self.table.clearSelection()
