"""Ninja Dentist - Appointments Management Module."""

from PySide6.QtCore import Qt, QDate, QTime, QSignalBlocker
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QComboBox,
    QDateEdit,
    QTimeEdit,
    QLineEdit,
    QTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QAbstractItemView,
)

from database.db import get_connection


APPOINTMENT_TYPES = [
    "كشف",
    "جلسة علاج",
    "متابعة",
    "طوارئ",
    "استشارة",
]

APPOINTMENT_STATUSES = [
    "محجوز",
    "حضر المريض",
    "بدأ الكشف",
    "اكتمل",
    "أُلغي",
    "لم يحضر",
]

CANCELLED_STATUS = "أُلغي"


class AppointmentsPage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.selected_appointment_id = None
        self.all_dates_mode = False

        self.build_ui()
        self.load_patients()
        self.load_appointments()

    # =========================================
    # USER INTERFACE
    # =========================================

    def build_ui(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(12)

        title = QLabel("إدارة المواعيد والحجوزات")
        title.setStyleSheet(
            "font-size: 22px; font-weight: bold; padding: 5px;"
        )
        main_layout.addWidget(title)

        subtitle = QLabel(
            "تسجيل المواعيد ومتابعة حالة الحضور وتنظيم جدول العيادة"
        )
        subtitle.setStyleSheet("color: #777;")
        main_layout.addWidget(subtitle)

        # Appointment form

        form_group = QGroupBox("بيانات الموعد")
        form_layout = QFormLayout(form_group)
        form_layout.setSpacing(10)

        self.patient_combo = QComboBox()
        self.patient_combo.setMinimumHeight(36)

        self.appointment_date = QDateEdit()
        self.appointment_date.setCalendarPopup(True)
        self.appointment_date.setDisplayFormat("yyyy-MM-dd")
        self.appointment_date.setDate(QDate.currentDate())
        self.appointment_date.setMinimumHeight(36)

        self.start_time = QTimeEdit()
        self.start_time.setDisplayFormat("HH:mm")
        self.start_time.setTime(QTime(10, 0))
        self.start_time.setMinimumHeight(36)

        self.end_time = QTimeEdit()
        self.end_time.setDisplayFormat("HH:mm")
        self.end_time.setTime(QTime(10, 30))
        self.end_time.setMinimumHeight(36)

        self.dentist_input = QLineEdit()
        self.dentist_input.setPlaceholderText("اسم الطبيب المسؤول")
        self.dentist_input.setMinimumHeight(36)

        self.type_combo = QComboBox()
        self.type_combo.addItems(APPOINTMENT_TYPES)
        self.type_combo.setMinimumHeight(36)

        self.status_combo = QComboBox()
        self.status_combo.addItems(APPOINTMENT_STATUSES)
        self.status_combo.setMinimumHeight(36)

        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("ملاحظات الموعد...")
        self.notes_input.setMaximumHeight(75)

        form_layout.addRow("المريض:", self.patient_combo)
        form_layout.addRow("تاريخ الموعد:", self.appointment_date)

        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("من:"))
        time_layout.addWidget(self.start_time)
        time_layout.addWidget(QLabel("إلى:"))
        time_layout.addWidget(self.end_time)

        form_layout.addRow("التوقيت:", time_layout)
        form_layout.addRow("الطبيب:", self.dentist_input)
        form_layout.addRow("نوع الموعد:", self.type_combo)
        form_layout.addRow("الحالة:", self.status_combo)
        form_layout.addRow("ملاحظات:", self.notes_input)

        main_layout.addWidget(form_group)

        # Buttons

        buttons_layout = QHBoxLayout()

        self.save_button = QPushButton("حفظ الموعد")
        self.save_button.clicked.connect(self.save_appointment)

        self.new_button = QPushButton("موعد جديد")
        self.new_button.clicked.connect(self.clear_form)

        self.cancel_button = QPushButton("إلغاء الموعد")
        self.cancel_button.clicked.connect(self.cancel_appointment)

        self.refresh_button = QPushButton("تحديث الجدول")
        self.refresh_button.clicked.connect(self.load_appointments)

        buttons_layout.addWidget(self.save_button)
        buttons_layout.addWidget(self.new_button)
        buttons_layout.addWidget(self.cancel_button)
        buttons_layout.addWidget(self.refresh_button)

        main_layout.addLayout(buttons_layout)

        # Search and date filter

        filter_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "بحث باسم المريض أو رقم الهاتف أو الطبيب..."
        )
        self.search_input.textChanged.connect(
            self.load_appointments
        )

        self.filter_date = QDateEdit()
        self.filter_date.setCalendarPopup(True)
        self.filter_date.setDisplayFormat("yyyy-MM-dd")
        self.filter_date.setDate(QDate.currentDate())

        self.filter_date.dateChanged.connect(
            self.on_filter_date_changed
        )

        self.all_dates_button = QPushButton("عرض كل التواريخ")
        self.all_dates_button.clicked.connect(
            self.toggle_all_dates
        )

        filter_layout.addWidget(self.search_input, 3)
        filter_layout.addWidget(QLabel("تاريخ العرض:"))
        filter_layout.addWidget(self.filter_date)
        filter_layout.addWidget(self.all_dates_button)

        main_layout.addLayout(filter_layout)

        # Appointments table

        self.table = QTableWidget()
        self.table.setColumnCount(8)

        self.table.setHorizontalHeaderLabels([
            "التاريخ",
            "من",
            "إلى",
            "اسم المريض",
            "الهاتف",
            "الطبيب",
            "نوع الموعد",
            "الحالة",
        ])

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)

        self.table.itemSelectionChanged.connect(
            self.on_table_selection_changed
        )

        main_layout.addWidget(self.table)

        self.summary_label = QLabel("عدد المواعيد: 0")
        self.summary_label.setStyleSheet(
            "font-weight: bold; padding: 5px;"
        )

        main_layout.addWidget(self.summary_label)

    # =========================================
    # PATIENTS
    # =========================================

    def load_patients(self):

        self.patient_combo.clear()

        try:
            with get_connection() as connection:

                patients = connection.execute("""
                    SELECT id, patient_code, full_name, phone
                    FROM patients
                    WHERE is_active = 1
                    ORDER BY full_name
                """).fetchall()

            for patient in patients:

                display_name = (
                    f"{patient['full_name']} "
                    f"({patient['patient_code']})"
                )

                if patient["phone"]:
                    display_name += f" - {patient['phone']}"

                self.patient_combo.addItem(
                    display_name,
                    patient["id"]
                )

        except Exception as error:

            QMessageBox.critical(
                self,
                "خطأ",
                f"تعذر تحميل قائمة المرضى:\n{error}"
            )

    # =========================================
    # AUDIT LOG
    # =========================================

    def write_audit_log(
        self,
        connection,
        action,
        appointment_id,
        details
    ):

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
            "appointments",
            appointment_id,
            details
        ))

    # =========================================
    # FILTER CONTROL
    # =========================================

    def toggle_all_dates(self):

        self.all_dates_mode = not self.all_dates_mode

        if self.all_dates_mode:
            self.all_dates_button.setText("عرض تاريخ محدد")
        else:
            self.all_dates_button.setText("عرض كل التواريخ")

        self.load_appointments()

    def on_filter_date_changed(self, date):

        self.all_dates_mode = False
        self.all_dates_button.setText("عرض كل التواريخ")

        self.load_appointments()

    # =========================================
    # VALIDATION
    # =========================================

    def validate_form(self):

        if self.patient_combo.currentData() is None:

            QMessageBox.warning(
                self,
                "بيانات ناقصة",
                "يجب اختيار المريض."
            )

            return False

        start = self.start_time.time()
        end = self.end_time.time()

        if end <= start:

            QMessageBox.warning(
                self,
                "توقيت غير صحيح",
                "وقت نهاية الموعد يجب أن يكون بعد وقت البداية."
            )

            return False

        if not self.dentist_input.text().strip():

            QMessageBox.warning(
                self,
                "بيانات ناقصة",
                "يرجى إدخال اسم الطبيب المسؤول."
            )

            return False

        return True

    # =========================================
    # OVERLAP CHECK
    # =========================================

    def has_time_conflict(self):

        # الموعد الملغي لا يحجز وقت الطبيب

        if self.status_combo.currentText() == CANCELLED_STATUS:
            return False

        appointment_date = self.appointment_date.date().toString(
            "yyyy-MM-dd"
        )

        start = self.start_time.time().toString("HH:mm")
        end = self.end_time.time().toString("HH:mm")

        dentist = self.dentist_input.text().strip()

        with get_connection() as connection:

            query = """
                SELECT id
                FROM appointments
                WHERE appointment_date = ?

                  AND LOWER(TRIM(COALESCE(dentist_name, '')))
                      = LOWER(TRIM(?))

                  AND status != ?

                  AND start_time < ?
                  AND end_time > ?
            """

            params = [
                appointment_date,
                dentist,
                CANCELLED_STATUS,
                end,
                start,
            ]

            if self.selected_appointment_id is not None:

                query += " AND id != ?"
                params.append(self.selected_appointment_id)

            conflict = connection.execute(
                query,
                params
            ).fetchone()

        return conflict is not None

    # =========================================
    # SAVE / UPDATE
    # =========================================

    def save_appointment(self):

        if not self.validate_form():
            return

        try:

            if self.has_time_conflict():

                QMessageBox.warning(
                    self,
                    "تعارض في المواعيد",
                    "يوجد موعد آخر للطبيب نفسه في توقيت متداخل.\n"
                    "يرجى اختيار توقيت مختلف."
                )

                return

            patient_id = self.patient_combo.currentData()

            appointment_date = self.appointment_date.date().toString(
                "yyyy-MM-dd"
            )

            start = self.start_time.time().toString("HH:mm")
            end = self.end_time.time().toString("HH:mm")

            dentist = self.dentist_input.text().strip()

            appointment_type = self.type_combo.currentText()
            status = self.status_combo.currentText()

            notes = self.notes_input.toPlainText().strip()

            with get_connection() as connection:

                if self.selected_appointment_id is None:

                    cursor = connection.execute("""
                        INSERT INTO appointments (
                            patient_id,
                            appointment_date,
                            start_time,
                            end_time,
                            dentist_name,
                            appointment_type,
                            status,
                            notes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        patient_id,
                        appointment_date,
                        start,
                        end,
                        dentist,
                        appointment_type,
                        status,
                        notes,
                    ))

                    appointment_id = cursor.lastrowid

                    self.write_audit_log(
                        connection,
                        "CREATE",
                        appointment_id,
                        "تم إنشاء موعد جديد"
                    )

                    message = "تم حفظ الموعد بنجاح."

                else:

                    appointment_id = self.selected_appointment_id

                    connection.execute("""
                        UPDATE appointments
                        SET
                            patient_id = ?,
                            appointment_date = ?,
                            start_time = ?,
                            end_time = ?,
                            dentist_name = ?,
                            appointment_type = ?,
                            status = ?,
                            notes = ?,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (
                        patient_id,
                        appointment_date,
                        start,
                        end,
                        dentist,
                        appointment_type,
                        status,
                        notes,
                        appointment_id,
                    ))

                    self.write_audit_log(
                        connection,
                        "UPDATE",
                        appointment_id,
                        "تم تعديل بيانات الموعد"
                    )

                    message = "تم تحديث الموعد بنجاح."

            QMessageBox.information(
                self,
                "تم الحفظ",
                message
            )

            self.clear_form()
            self.load_appointments()

        except Exception as error:

            QMessageBox.critical(
                self,
                "خطأ",
                f"تعذر حفظ الموعد:\n{error}"
            )

    # =========================================
    # LOAD APPOINTMENTS
    # =========================================

        def load_appointments(self, *args):
            self.selected_appointment_id = None
            self.save_button.setText("حفظ الموعد")

            search_text = self.search_input.text().strip()

        query = """
            SELECT
                a.id,
                a.appointment_date,
                a.start_time,
                a.end_time,
                p.full_name,
                p.phone,
                a.dentist_name,
                a.appointment_type,
                a.status,
                a.patient_id,
                a.notes

            FROM appointments a

            INNER JOIN patients p
                ON p.id = a.patient_id

            WHERE 1 = 1
        """

        params = []

        # Date filter

        if not self.all_dates_mode:

            selected_date = self.filter_date.date().toString(
                "yyyy-MM-dd"
            )

            query += " AND a.appointment_date = ?"
            params.append(selected_date)

        # Search filter

        if search_text:

            query += """
                AND (
                    p.full_name LIKE ?
                    OR p.phone LIKE ?
                    OR a.dentist_name LIKE ?
                )
            """

            search_value = f"%{search_text}%"

            params.extend([
                search_value,
                search_value,
                search_value,
            ])

        query += """
            ORDER BY
                a.appointment_date,
                a.start_time
        """

        try:

            with get_connection() as connection:

                appointments = connection.execute(
                    query,
                    params
                ).fetchall()

            # Prevent selection events while refreshing

            self.table.blockSignals(True)

            self.table.setRowCount(0)

            for appointment in appointments:

                row = self.table.rowCount()
                self.table.insertRow(row)

                values = [
                    appointment["appointment_date"],
                    appointment["start_time"],
                    appointment["end_time"],
                    appointment["full_name"],
                    appointment["phone"] or "",
                    appointment["dentist_name"] or "",
                    appointment["appointment_type"],
                    appointment["status"],
                ]

                for column, value in enumerate(values):

                    item = QTableWidgetItem(str(value))

                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                    )

                    if column == 0:

                        item.setData(
                            Qt.ItemDataRole.UserRole,
                            appointment["id"]
                        )

                    self.table.setItem(
                        row,
                        column,
                        item
                    )

            self.table.blockSignals(False)

            self.summary_label.setText(
                f"عدد المواعيد: {len(appointments)}"
            )

        except Exception as error:

            self.table.blockSignals(False)

            QMessageBox.critical(
                self,
                "خطأ",
                f"تعذر تحميل المواعيد:\n{error}"
            )

    # =========================================
    # SELECT APPOINTMENT
    # =========================================

    def on_table_selection_changed(self):

        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        row = selected_rows[0].row()

        item = self.table.item(row, 0)

        if item is None:
            return

        appointment_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        if appointment_id is None:
            return

        try:

            with get_connection() as connection:

                appointment = connection.execute("""
                    SELECT *
                    FROM appointments
                    WHERE id = ?
                """, (appointment_id,)).fetchone()

            if appointment is None:
                return

            self.selected_appointment_id = appointment_id

            patient_index = self.patient_combo.findData(
                appointment["patient_id"]
            )

            if patient_index >= 0:
                self.patient_combo.setCurrentIndex(patient_index)

            # Block date signal to avoid changing the active filter
            # while loading the selected appointment.

            with QSignalBlocker(self.appointment_date):

                date_value = QDate.fromString(
                    appointment["appointment_date"],
                    "yyyy-MM-dd"
                )

                self.appointment_date.setDate(date_value)

            self.start_time.setTime(
                QTime.fromString(
                    appointment["start_time"],
                    "HH:mm"
                )
            )

            self.end_time.setTime(
                QTime.fromString(
                    appointment["end_time"],
                    "HH:mm"
                )
            )

            self.dentist_input.setText(
                appointment["dentist_name"] or ""
            )

            self.type_combo.setCurrentText(
                appointment["appointment_type"]
            )

            self.status_combo.setCurrentText(
                appointment["status"]
            )

            self.notes_input.setPlainText(
                appointment["notes"] or ""
            )

            self.save_button.setText("تحديث الموعد")

        except Exception as error:

            QMessageBox.warning(
                self,
                "خطأ",
                f"تعذر تحميل بيانات الموعد:\n{error}"
            )

    # =========================================
    # CANCEL APPOINTMENT
    # =========================================

    def cancel_appointment(self):

        if self.selected_appointment_id is None:

            QMessageBox.warning(
                self,
                "تنبيه",
                "اختر موعداً من الجدول أولاً."
            )

            return

        answer = QMessageBox.question(
            self,
            "تأكيد الإلغاء",
            "هل تريد إلغاء هذا الموعد؟"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:

            appointment_id = self.selected_appointment_id

            with get_connection() as connection:

                connection.execute("""
                    UPDATE appointments
                    SET
                        status = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (
                    CANCELLED_STATUS,
                    appointment_id,
                ))

                self.write_audit_log(
                    connection,
                    "CANCEL",
                    appointment_id,
                    "تم إلغاء الموعد"
                )

            self.clear_form()
            self.load_appointments()

            QMessageBox.information(
                self,
                "تم الإلغاء",
                "تم إلغاء الموعد."
            )

        except Exception as error:

            QMessageBox.critical(
                self,
                "خطأ",
                f"تعذر إلغاء الموعد:\n{error}"
            )

    # =========================================
    # CLEAR FORM
    # =========================================

    def clear_form(self):

        self.selected_appointment_id = None

        self.patient_combo.setCurrentIndex(0)

        self.appointment_date.setDate(
            QDate.currentDate()
        )

        self.start_time.setTime(
            QTime(10, 0)
        )

        self.end_time.setTime(
            QTime(10, 30)
        )

        self.dentist_input.clear()

        self.type_combo.setCurrentIndex(0)

        self.status_combo.setCurrentText("محجوز")

        self.notes_input.clear()

        self.table.clearSelection()

        self.save_button.setText("حفظ الموعد")
