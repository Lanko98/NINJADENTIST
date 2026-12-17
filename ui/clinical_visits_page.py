
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QFrame,
    QLabel,
    QPushButton,
    QComboBox,
    QLineEdit,
    QTextEdit,
    QDateEdit,
    QTimeEdit,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
    QHeaderView,
    QSplitter,
    QScrollArea,
    QSizePolicy,
    QLayout,
)
from PySide6.QtCore import Qt, QDate, QTime

from database.db import get_connection


class ClinicalVisitsPage(QWidget):

    def __init__(self):
        super().__init__()

        self.current_patient_id = None
        self.current_visit_id = None

        self.build_interface()
        self.load_patients()

    # ---------------------------------
    # Main Interface
    # ---------------------------------

    def build_interface(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        heading = QLabel("إدارة الزيارات الإكلينيكية")
        heading.setObjectName("PageTitle")

        description = QLabel(
            "تسجيل ومراجعة الفحوصات والزيارات الطبية للمرضى."
        )
        description.setObjectName("Muted")

        main_layout.addWidget(heading)
        main_layout.addWidget(description)

        # Patient Selection

        patient_card = QFrame()
        patient_card.setObjectName("ContentCard")

        patient_layout = QHBoxLayout(patient_card)
        patient_layout.setContentsMargins(15, 12, 15, 12)

        patient_label = QLabel("المريض:")

        self.patient_combo = QComboBox()
        self.patient_combo.setMinimumHeight(38)

        self.patient_combo.currentIndexChanged.connect(
            self.on_patient_changed
        )

        patient_layout.addWidget(patient_label)
        patient_layout.addWidget(self.patient_combo, 1)

        main_layout.addWidget(patient_card)

        # Main Splitter

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # ---------------------------------
        # Visits List
        # ---------------------------------

        visits_card = QFrame()
        visits_card.setObjectName("ContentCard")
        visits_card.setMinimumWidth(280)

        visits_layout = QVBoxLayout(visits_card)
        visits_layout.setContentsMargins(12, 12, 12, 12)
        visits_layout.setSpacing(10)

        visits_title = QLabel("سجل الزيارات")
        visits_title.setObjectName("SectionTitle")

        self.visits_table = QTableWidget()
        self.visits_table.setColumnCount(4)

        self.visits_table.setHorizontalHeaderLabels([
            "رقم",
            "التاريخ",
            "الشكوى الرئيسية",
            "التشخيص",
        ])

        self.visits_table.setColumnHidden(0, True)

        self.visits_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.visits_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.visits_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )

        self.visits_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.visits_table.setWordWrap(True)
        self.visits_table.verticalHeader().setDefaultSectionSize(42)

        self.visits_table.itemSelectionChanged.connect(
            self.on_visit_selected
        )

        visits_layout.addWidget(visits_title)
        visits_layout.addWidget(self.visits_table, 1)

        # ---------------------------------
        # Visit Form Card
        # ---------------------------------

        form_card = QFrame()
        form_card.setObjectName("ContentCard")
        form_card.setMinimumWidth(430)

        form_card.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred
        )

        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(15, 15, 15, 15)
        form_layout.setSpacing(12)

        form_layout.setSizeConstraint(
            QLayout.SizeConstraint.SetMinimumSize
        )

        form_title = QLabel("بيانات الزيارة")
        form_title.setObjectName("SectionTitle")

        form_layout.addWidget(form_title)

        # ---------------------------------
        # Basic Visit Information
        # ---------------------------------

        self.form = QFormLayout()
        self.form.setSpacing(10)
        self.form.setHorizontalSpacing(12)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )

        # Date

        self.visit_date = QDateEdit()
        self.visit_date.setCalendarPopup(True)
        self.visit_date.setDisplayFormat("yyyy-MM-dd")
        self.visit_date.setDate(QDate.currentDate())
        self.visit_date.setMinimumHeight(38)

        self.form.addRow("تاريخ الزيارة:", self.visit_date)

        # Time

        self.visit_time = QTimeEdit()
        self.visit_time.setDisplayFormat("HH:mm")
        self.visit_time.setTime(QTime.currentTime())
        self.visit_time.setMinimumHeight(38)

        self.form.addRow("وقت الزيارة:", self.visit_time)

        # Dentist

        self.dentist_name = QLineEdit()
        self.dentist_name.setPlaceholderText("اسم الطبيب المعالج")
        self.dentist_name.setMinimumHeight(38)

        self.form.addRow("الطبيب:", self.dentist_name)

        # Text Fields

        self.chief_complaint = self.create_text_field(
            "سبب الزيارة والشكوى الرئيسية"
        )

        self.clinical_examination = self.create_text_field(
            "نتائج الفحص الإكلينيكي"
        )

        self.diagnosis = self.create_text_field(
            "التشخيص الطبي"
        )

        self.treatment_performed = self.create_text_field(
            "الإجراءات العلاجية التي تم تنفيذها"
        )

        self.prescriptions = self.create_text_field(
            "الأدوية والوصفات الطبية"
        )

        self.recommendations = self.create_text_field(
            "التوصيات والتعليمات"
        )

        self.clinical_notes = self.create_text_field(
            "ملاحظات إضافية"
        )

        self.form.addRow("الشكوى:", self.chief_complaint)
        self.form.addRow("الفحص:", self.clinical_examination)
        self.form.addRow("التشخيص:", self.diagnosis)
        self.form.addRow("الإجراء المنفذ:", self.treatment_performed)
        self.form.addRow("الوصفات:", self.prescriptions)
        self.form.addRow("التوصيات:", self.recommendations)
        self.form.addRow("ملاحظات:", self.clinical_notes)

        form_layout.addLayout(self.form)

        # ---------------------------------
        # Vital Signs
        # ---------------------------------

        vital_title = QLabel("العلامات الحيوية")
        vital_title.setObjectName("SectionTitle")

        form_layout.addWidget(vital_title)

        self.blood_pressure = QLineEdit()
        self.blood_pressure.setPlaceholderText("مثال: 120/80")
        self.blood_pressure.setMinimumHeight(38)

        self.pulse = QLineEdit()
        self.pulse.setPlaceholderText("عدد النبض في الدقيقة")
        self.pulse.setMinimumHeight(38)

        self.blood_glucose = QLineEdit()
        self.blood_glucose.setPlaceholderText("قيمة السكر ووحدته")
        self.blood_glucose.setMinimumHeight(38)

        self.temperature = QLineEdit()
        self.temperature.setPlaceholderText("درجة الحرارة")
        self.temperature.setMinimumHeight(38)

        vital_form = QFormLayout()
        vital_form.setSpacing(10)
        vital_form.setHorizontalSpacing(12)
        vital_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        vital_form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )

        vital_form.addRow("ضغط الدم:", self.blood_pressure)
        vital_form.addRow("النبض:", self.pulse)
        vital_form.addRow("سكر الدم:", self.blood_glucose)
        vital_form.addRow("الحرارة:", self.temperature)

        form_layout.addLayout(vital_form)

        # ---------------------------------
        # Buttons
        # ---------------------------------

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)

        self.new_button = QPushButton("زيارة جديدة")
        self.new_button.setMinimumHeight(42)
        self.new_button.clicked.connect(self.new_visit)

        self.save_button = QPushButton("حفظ الزيارة")
        self.save_button.setMinimumHeight(42)
        self.save_button.clicked.connect(self.save_visit)

        buttons_layout.addWidget(self.new_button)
        buttons_layout.addWidget(self.save_button)

        form_layout.addLayout(buttons_layout)

        # ---------------------------------
        # Form Scroll Area
        # ---------------------------------

        form_scroll = QScrollArea()
        form_scroll.setWidgetResizable(True)
        form_scroll.setFrameShape(QFrame.Shape.NoFrame)
        form_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        form_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        form_scroll.setWidget(form_card)
        form_scroll.setMinimumWidth(450)

        # ---------------------------------
        # Splitter Configuration
        # ---------------------------------

        splitter.addWidget(visits_card)
        splitter.addWidget(form_scroll)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        splitter.setSizes([400, 700])

        main_layout.addWidget(splitter, 1)

        # ---------------------------------
        # Status
        # ---------------------------------

        self.status_label = QLabel(
            "اختر مريضاً لعرض زياراته."
        )
        self.status_label.setObjectName("Muted")

        main_layout.addWidget(self.status_label)

    # ---------------------------------
    # Create Text Field
    # ---------------------------------

    def create_text_field(self, placeholder):

        editor = QTextEdit()
        editor.setPlaceholderText(placeholder)

        editor.setMinimumHeight(65)
        editor.setMaximumHeight(90)

        editor.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )

        return editor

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

        self.current_visit_id = None

        self.visits_table.setRowCount(0)
        self.clear_form()

        if self.current_patient_id is None:

            self.status_label.setText(
                "اختر مريضاً لعرض زياراته."
            )

            return

        self.load_visits()

        self.status_label.setText(
            "تم تحميل سجل زيارات المريض."
        )

    # ---------------------------------
    # Load Visits
    # ---------------------------------

    def load_visits(self):

        self.visits_table.setRowCount(0)

        if self.current_patient_id is None:
            return

        with get_connection() as connection:

            visits = connection.execute("""
                SELECT
                    id,
                    visit_date,
                    chief_complaint,
                    diagnosis
                FROM clinical_visits
                WHERE patient_id = ?
                ORDER BY visit_date DESC, id DESC
            """, (self.current_patient_id,)).fetchall()

        for visit in visits:

            row = self.visits_table.rowCount()
            self.visits_table.insertRow(row)

            values = [
                visit["id"],
                visit["visit_date"],
                visit["chief_complaint"] or "",
                visit["diagnosis"] or "",
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))
                item.setData(Qt.ItemDataRole.UserRole, visit["id"])

                self.visits_table.setItem(
                    row,
                    column,
                    item
                )

    # ---------------------------------
    # New Visit
    # ---------------------------------

    def new_visit(self):

        if self.current_patient_id is None:

            QMessageBox.warning(
                self,
                "تنبيه",
                "اختر المريض أولاً."
            )

            return

        self.current_visit_id = None
        self.clear_form()

        self.visit_date.setDate(QDate.currentDate())
        self.visit_time.setTime(QTime.currentTime())

        self.visits_table.clearSelection()

        self.status_label.setText(
            "إدخال زيارة جديدة للمريض المحدد."
        )

    # ---------------------------------
    # Clear Form
    # ---------------------------------

    def clear_form(self):

        self.current_visit_id = None

        self.visit_date.setDate(QDate.currentDate())
        self.visit_time.setTime(QTime.currentTime())

        self.dentist_name.clear()

        self.chief_complaint.clear()
        self.clinical_examination.clear()
        self.diagnosis.clear()
        self.treatment_performed.clear()
        self.prescriptions.clear()
        self.recommendations.clear()
        self.clinical_notes.clear()

        self.blood_pressure.clear()
        self.pulse.clear()
        self.blood_glucose.clear()
        self.temperature.clear()

    # ---------------------------------
    # Select Visit
    # ---------------------------------

    def on_visit_selected(self):

        selected = self.visits_table.selectedItems()

        if not selected:
            return

        visit_id = selected[0].data(Qt.ItemDataRole.UserRole)

        if visit_id is None:
            return

        self.load_visit_details(visit_id)

    # ---------------------------------
    # Load Visit Details
    # ---------------------------------

    def load_visit_details(self, visit_id):

        with get_connection() as connection:

            visit = connection.execute("""
                SELECT *
                FROM clinical_visits
                WHERE id = ?
                AND patient_id = ?
            """, (
                visit_id,
                self.current_patient_id
            )).fetchone()

        if not visit:
            return

        self.current_visit_id = visit["id"]

        date_value = QDate.fromString(
            visit["visit_date"],
            "yyyy-MM-dd"
        )

        if date_value.isValid():
            self.visit_date.setDate(date_value)

        time_value = QTime.fromString(
            visit["visit_time"] or "00:00",
            "HH:mm"
        )

        if time_value.isValid():
            self.visit_time.setTime(time_value)

        self.dentist_name.setText(
            visit["dentist_name"] or ""
        )

        self.chief_complaint.setPlainText(
            visit["chief_complaint"] or ""
        )

        self.clinical_examination.setPlainText(
            visit["clinical_examination"] or ""
        )

        self.diagnosis.setPlainText(
            visit["diagnosis"] or ""
        )

        self.treatment_performed.setPlainText(
            visit["treatment_performed"] or ""
        )

        self.prescriptions.setPlainText(
            visit["prescriptions"] or ""
        )

        self.recommendations.setPlainText(
            visit["recommendations"] or ""
        )

        self.clinical_notes.setPlainText(
            visit["clinical_notes"] or ""
        )

        self.blood_pressure.setText(
            visit["blood_pressure"] or ""
        )

        self.pulse.setText(
            visit["pulse"] or ""
        )

        self.blood_glucose.setText(
            visit["blood_glucose"] or ""
        )

        self.temperature.setText(
            visit["temperature"] or ""
        )

        self.status_label.setText(
            f"عرض الزيارة رقم {visit_id} - يمكنك تعديلها وحفظها."
        )

    # ---------------------------------
    # Save Visit
    # ---------------------------------

    def save_visit(self):

        if self.current_patient_id is None:

            QMessageBox.warning(
                self,
                "تنبيه",
                "يجب اختيار مريض أولاً."
            )

            return

        complaint = (
            self.chief_complaint.toPlainText().strip()
        )

        examination = (
            self.clinical_examination.toPlainText().strip()
        )

        diagnosis = (
            self.diagnosis.toPlainText().strip()
        )

        if not complaint and not examination and not diagnosis:

            QMessageBox.warning(
                self,
                "بيانات غير مكتملة",
                "أدخل الشكوى أو الفحص أو التشخيص على الأقل."
            )

            return

        visit_date = self.visit_date.date().toString(
            "yyyy-MM-dd"
        )

        visit_time = self.visit_time.time().toString(
            "HH:mm"
        )

        data = (
            visit_date,
            visit_time,
            complaint,
            examination,
            diagnosis,
            self.treatment_performed.toPlainText().strip(),
            self.prescriptions.toPlainText().strip(),
            self.recommendations.toPlainText().strip(),
            self.clinical_notes.toPlainText().strip(),
            self.blood_pressure.text().strip(),
            self.pulse.text().strip(),
            self.blood_glucose.text().strip(),
            self.temperature.text().strip(),
            self.dentist_name.text().strip(),
        )

        try:

            with get_connection() as connection:

                if self.current_visit_id is None:

                    cursor = connection.execute("""
                        INSERT INTO clinical_visits (
                            patient_id,
                            visit_date,
                            visit_time,
                            chief_complaint,
                            clinical_examination,
                            diagnosis,
                            treatment_performed,
                            prescriptions,
                            recommendations,
                            clinical_notes,
                            blood_pressure,
                            pulse,
                            blood_glucose,
                            temperature,
                            dentist_name
                        )
                        VALUES (
                            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                            ?, ?, ?, ?, ?
                        )
                    """, (
                        self.current_patient_id,
                        *data
                    ))

                    visit_id = cursor.lastrowid

                    action = "CREATE"

                else:

                    visit_id = self.current_visit_id

                    connection.execute("""
                        UPDATE clinical_visits
                        SET
                            visit_date = ?,
                            visit_time = ?,
                            chief_complaint = ?,
                            clinical_examination = ?,
                            diagnosis = ?,
                            treatment_performed = ?,
                            prescriptions = ?,
                            recommendations = ?,
                            clinical_notes = ?,
                            blood_pressure = ?,
                            pulse = ?,
                            blood_glucose = ?,
                            temperature = ?,
                            dentist_name = ?,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                        AND patient_id = ?
                    """, (
                        *data,
                        visit_id,
                        self.current_patient_id
                    ))

                    action = "UPDATE"

                connection.execute("""
                    INSERT INTO audit_log (
                        action,
                        module,
                        record_id,
                        details
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    action,
                    "CLINICAL_VISITS",
                    visit_id,
                    f"Clinical visit {action.lower()}"
                ))

                connection.commit()

            self.load_visits()

            self.current_visit_id = visit_id

            for row in range(self.visits_table.rowCount()):

                item = self.visits_table.item(row, 0)

                if item and item.data(Qt.ItemDataRole.UserRole) == visit_id:

                    self.visits_table.selectRow(row)
                    break

            self.status_label.setText(
                f"تم حفظ الزيارة رقم {visit_id} بنجاح."
            )

            QMessageBox.information(
                self,
                "تم الحفظ",
                "تم حفظ بيانات الزيارة بنجاح."
            )

        except Exception as error:

            QMessageBox.critical(
                self,
                "خطأ في الحفظ",
                f"تعذر حفظ الزيارة:\n{error}"
            )
