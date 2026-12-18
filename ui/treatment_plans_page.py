
"""Ninja Dentist - Treatment Plans Management."""

from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QLabel, QPushButton, QComboBox, QDateEdit,
    QLineEdit, QTextEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QAbstractItemView,
    QDoubleSpinBox
)

from database.db import get_connection


PLAN_STATUSES = ["مسودة", "معتمدة", "قيد التنفيذ", "مكتملة", "متوقفة"]
ITEM_STATUSES = ["مخطط", "قيد التنفيذ", "مكتمل", "مؤجل", "ملغي"]
PRIORITIES = ["عادي", "مهم", "عاجل"]


class TreatmentPlansPage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.selected_plan_id = None
        self.items = []

        self.build_ui()
        self.load_patients()
        self.load_plans()

    def build_ui(self):
        main = QVBoxLayout(self)
        main.setContentsMargins(18, 18, 18, 18)
        main.setSpacing(10)

        title = QLabel("إدارة خطط العلاج")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        main.addWidget(title)

        # Plan details
        plan_group = QGroupBox("بيانات الخطة العلاجية")
        form = QFormLayout(plan_group)

        self.patient_combo = QComboBox()
        self.plan_title = QLineEdit()
        self.plan_title.setPlaceholderText("مثال: خطة علاج كاملة للفك العلوي")

        self.diagnosis = QTextEdit()
        self.diagnosis.setMaximumHeight(65)

        self.dentist = QLineEdit()

        self.plan_date = QDateEdit()
        self.plan_date.setCalendarPopup(True)
        self.plan_date.setDisplayFormat("yyyy-MM-dd")
        self.plan_date.setDate(QDate.currentDate())

        self.plan_status = QComboBox()
        self.plan_status.addItems(PLAN_STATUSES)

        self.plan_notes = QTextEdit()
        self.plan_notes.setMaximumHeight(65)

        form.addRow("المريض:", self.patient_combo)
        form.addRow("عنوان الخطة:", self.plan_title)
        form.addRow("التشخيص:", self.diagnosis)
        form.addRow("الطبيب:", self.dentist)
        form.addRow("تاريخ الخطة:", self.plan_date)
        form.addRow("حالة الخطة:", self.plan_status)
        form.addRow("ملاحظات:", self.plan_notes)

        main.addWidget(plan_group)

        # New item controls
        item_group = QGroupBox("بنود الخطة العلاجية")
        item_layout = QVBoxLayout(item_group)

        item_form = QHBoxLayout()

        self.tooth_input = QLineEdit()
        self.tooth_input.setPlaceholderText("رقم السن")

        self.procedure_input = QLineEdit()
        self.procedure_input.setPlaceholderText("الإجراء العلاجي")

        self.priority_combo = QComboBox()
        self.priority_combo.addItems(PRIORITIES)

        self.cost_input = QDoubleSpinBox()
        self.cost_input.setMaximum(99999999)
        self.cost_input.setDecimals(2)
        self.cost_input.setSuffix(" ج.م")

        self.add_item_button = QPushButton("إضافة بند")
        self.add_item_button.clicked.connect(self.add_item)

        item_form.addWidget(self.tooth_input, 1)
        item_form.addWidget(self.procedure_input, 3)
        item_form.addWidget(self.priority_combo, 1)
        item_form.addWidget(self.cost_input, 1)
        item_form.addWidget(self.add_item_button)

        item_layout.addLayout(item_form)

        self.items_table = QTableWidget()
        self.items_table.setColumnCount(5)
        self.items_table.setHorizontalHeaderLabels([
            "السن", "الإجراء", "الأولوية", "التكلفة التقديرية", "الحالة"
        ])
        self.items_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.items_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.items_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.items_table.setMinimumHeight(130)

        item_layout.addWidget(self.items_table)

        item_buttons = QHBoxLayout()

        self.remove_item_button = QPushButton("حذف البند المحدد")
        self.remove_item_button.clicked.connect(self.remove_item)

        self.total_label = QLabel("إجمالي التكلفة التقديرية: 0.00 ج.م")
        self.total_label.setStyleSheet("font-weight: bold;")

        item_buttons.addWidget(self.remove_item_button)
        item_buttons.addStretch()
        item_buttons.addWidget(self.total_label)

        item_layout.addLayout(item_buttons)
        main.addWidget(item_group)

        # Main actions
        actions = QHBoxLayout()

        self.save_button = QPushButton("حفظ الخطة")
        self.save_button.clicked.connect(self.save_plan)

        new_button = QPushButton("خطة جديدة")
        new_button.clicked.connect(self.clear_form)

        refresh_button = QPushButton("تحديث")
        refresh_button.clicked.connect(self.load_plans)

        actions.addWidget(self.save_button)
        actions.addWidget(new_button)
        actions.addWidget(refresh_button)

        main.addLayout(actions)

        # Search
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "ابحث باسم المريض أو عنوان الخطة..."
        )
        self.search_input.textChanged.connect(self.load_plans)
        main.addWidget(self.search_input)

        # Plans table
        self.plans_table = QTableWidget()
        self.plans_table.setColumnCount(6)
        self.plans_table.setHorizontalHeaderLabels([
            "رقم الخطة", "المريض", "عنوان الخطة",
            "التاريخ", "الإجمالي التقديري", "الحالة"
        ])

        self.plans_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.plans_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.plans_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.plans_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.plans_table.itemSelectionChanged.connect(
            self.select_plan
        )

        main.addWidget(self.plans_table, 1)

    # ---------------------------------
    # PATIENTS
    # ---------------------------------

    def load_patients(self):
        self.patient_combo.clear()

        try:
            with get_connection() as connection:
                patients = connection.execute("""
                    SELECT id, patient_code, full_name
                    FROM patients
                    WHERE is_active = 1
                    ORDER BY full_name
                """).fetchall()

            for patient in patients:
                self.patient_combo.addItem(
                    f"{patient['full_name']} ({patient['patient_code']})",
                    patient["id"]
                )

        except Exception as error:
            QMessageBox.critical(
                self, "خطأ", f"تعذر تحميل المرضى:\n{error}"
            )

    # ---------------------------------
    # ITEMS
    # ---------------------------------

    def add_item(self):
        procedure = self.procedure_input.text().strip()

        if not procedure:
            QMessageBox.warning(
                self, "بيانات ناقصة", "أدخل اسم الإجراء العلاجي."
            )
            return

        item = {
            "tooth_number": self.tooth_input.text().strip(),
            "procedure_name": procedure,
            "description": "",
            "priority": self.priority_combo.currentText(),
            "status": "مخطط",
            "estimated_cost": self.cost_input.value(),
            "notes": ""
        }

        self.items.append(item)
        self.refresh_items_table()

        self.tooth_input.clear()
        self.procedure_input.clear()
        self.cost_input.setValue(0)
        self.priority_combo.setCurrentIndex(0)

    def remove_item(self):
        row = self.items_table.currentRow()

        if row < 0 or row >= len(self.items):
            QMessageBox.warning(
                self, "تنبيه", "اختر بندًا من القائمة أولاً."
            )
            return

        self.items.pop(row)
        self.refresh_items_table()

    def refresh_items_table(self):
        self.items_table.setRowCount(0)
        total = 0

        for item in self.items:
            row = self.items_table.rowCount()
            self.items_table.insertRow(row)

            values = [
                item["tooth_number"],
                item["procedure_name"],
                item["priority"],
                f"{item['estimated_cost']:,.2f}",
                item["status"]
            ]

            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.items_table.setItem(row, column, cell)

            total += float(item["estimated_cost"])

        self.total_label.setText(
            f"إجمالي التكلفة التقديرية: {total:,.2f} ج.م"
        )

    # ---------------------------------
    # AUDIT LOG
    # ---------------------------------

    def write_audit(self, connection, action, plan_id, details):
        connection.execute("""
            INSERT INTO audit_log (action, module, record_id, details)
            VALUES (?, ?, ?, ?)
        """, (action, "treatment_plans", plan_id, details))

    # ---------------------------------
    # SAVE PLAN
    # ---------------------------------

    def save_plan(self):
        patient_id = self.patient_combo.currentData()
        title = self.plan_title.text().strip()

        if patient_id is None:
            QMessageBox.warning(
                self, "بيانات ناقصة", "يجب اختيار المريض."
            )
            return

        if not title:
            QMessageBox.warning(
                self, "بيانات ناقصة", "أدخل عنوان الخطة العلاجية."
            )
            return

        total = sum(float(item["estimated_cost"]) for item in self.items)

        try:
            with get_connection() as connection:

                values = (
                    patient_id,
                    title,
                    self.diagnosis.toPlainText().strip(),
                    self.dentist.text().strip(),
                    self.plan_date.date().toString("yyyy-MM-dd"),
                    self.plan_status.currentText(),
                    total,
                    self.plan_notes.toPlainText().strip()
                )

                if self.selected_plan_id is None:
                    cursor = connection.execute("""
                        INSERT INTO treatment_plans (
                            patient_id, plan_title, diagnosis,
                            dentist_name, created_date, status,
                            total_estimated, notes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, values)

                    plan_id = cursor.lastrowid
                    action = "CREATE"
                    message = "تم إنشاء الخطة العلاجية بنجاح."

                else:
                    plan_id = self.selected_plan_id

                    connection.execute("""
                        UPDATE treatment_plans
                        SET patient_id = ?,
                            plan_title = ?,
                            diagnosis = ?,
                            dentist_name = ?,
                            created_date = ?,
                            status = ?,
                            total_estimated = ?,
                            notes = ?,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, values + (plan_id,))

                    connection.execute("""
                        DELETE FROM treatment_plan_items
                        WHERE plan_id = ?
                    """, (plan_id,))

                    action = "UPDATE"
                    message = "تم تحديث الخطة العلاجية."

                for index, item in enumerate(self.items):
                    connection.execute("""
                        INSERT INTO treatment_plan_items (
                            plan_id, tooth_number, procedure_name,
                            description, priority, status,
                            estimated_cost, sequence, notes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        plan_id,
                        item["tooth_number"],
                        item["procedure_name"],
                        item["description"],
                        item["priority"],
                        item["status"],
                        item["estimated_cost"],
                        index,
                        item["notes"]
                    ))

                self.write_audit(
                    connection, action, plan_id, message
                )

            QMessageBox.information(self, "تم الحفظ", message)
            self.clear_form()
            self.load_plans()

        except Exception as error:
            QMessageBox.critical(
                self, "خطأ", f"تعذر حفظ الخطة:\n{error}"
            )

    # ---------------------------------
    # LOAD PLANS
    # ---------------------------------

    def load_plans(self, *args):
        search = self.search_input.text().strip()

        query = """
            SELECT
                tp.id,
                tp.plan_title,
                tp.created_date,
                tp.total_estimated,
                tp.status,
                p.full_name
            FROM treatment_plans tp
            INNER JOIN patients p ON p.id = tp.patient_id
            WHERE (
                p.full_name LIKE ?
                OR tp.plan_title LIKE ?
            )
            ORDER BY tp.id DESC
        """

        value = f"%{search}%"

        try:
            with get_connection() as connection:
                plans = connection.execute(
                    query, (value, value)
                ).fetchall()

            self.plans_table.blockSignals(True)
            self.plans_table.setRowCount(0)

            for plan in plans:
                row = self.plans_table.rowCount()
                self.plans_table.insertRow(row)

                values = [
                    plan["id"],
                    plan["full_name"],
                    plan["plan_title"],
                    plan["created_date"],
                    f"{plan['total_estimated']:,.2f}",
                    plan["status"]
                ]

                for column, value in enumerate(values):
                    cell = QTableWidgetItem(str(value))
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                    if column == 0:
                        cell.setData(
                            Qt.ItemDataRole.UserRole, plan["id"]
                        )

                    self.plans_table.setItem(row, column, cell)

            self.plans_table.blockSignals(False)

        except Exception as error:
            self.plans_table.blockSignals(False)
            QMessageBox.critical(
                self, "خطأ", f"تعذر تحميل الخطط:\n{error}"
            )

    # ---------------------------------
    # SELECT PLAN
    # ---------------------------------

    def select_plan(self):
        rows = self.plans_table.selectionModel().selectedRows()

        if not rows:
            return

        row = rows[0].row()
        item = self.plans_table.item(row, 0)

        if item is None:
            return

        plan_id = item.data(Qt.ItemDataRole.UserRole)

        try:
            with get_connection() as connection:
                plan = connection.execute("""
                    SELECT * FROM treatment_plans WHERE id = ?
                """, (plan_id,)).fetchone()

                plan_items = connection.execute("""
                    SELECT * FROM treatment_plan_items
                    WHERE plan_id = ?
                    ORDER BY sequence, id
                """, (plan_id,)).fetchall()

            if plan is None:
                return

            self.selected_plan_id = plan_id

            patient_index = self.patient_combo.findData(
                plan["patient_id"]
            )
            if patient_index >= 0:
                self.patient_combo.setCurrentIndex(patient_index)

            self.plan_title.setText(plan["plan_title"])
            self.diagnosis.setPlainText(plan["diagnosis"] or "")
            self.dentist.setText(plan["dentist_name"] or "")
            self.plan_date.setDate(
                QDate.fromString(plan["created_date"], "yyyy-MM-dd")
            )
            self.plan_status.setCurrentText(plan["status"])
            self.plan_notes.setPlainText(plan["notes"] or "")

            self.items = [
                {
                    "tooth_number": item["tooth_number"] or "",
                    "procedure_name": item["procedure_name"],
                    "description": item["description"] or "",
                    "priority": item["priority"] or "عادي",
                    "status": item["status"],
                    "estimated_cost": float(item["estimated_cost"]),
                    "notes": item["notes"] or ""
                }
                for item in plan_items
            ]

            self.refresh_items_table()
            self.save_button.setText("تحديث الخطة")

        except Exception as error:
            QMessageBox.warning(
                self, "خطأ", f"تعذر تحميل الخطة:\n{error}"
            )

    # ---------------------------------
    # CLEAR FORM
    # ---------------------------------

    def clear_form(self):
        self.selected_plan_id = None
        self.items = []

        self.patient_combo.setCurrentIndex(0)
        self.plan_title.clear()
        self.diagnosis.clear()
        self.dentist.clear()
        self.plan_date.setDate(QDate.currentDate())
        self.plan_status.setCurrentText("مسودة")
        self.plan_notes.clear()

        self.tooth_input.clear()
        self.procedure_input.clear()
        self.cost_input.setValue(0)

        self.plans_table.clearSelection()
        self.refresh_items_table()
        self.save_button.setText("حفظ الخطة")
