"""Ninja Dentist - Employees, Dentists & Payroll Module."""

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from config import CURRENCY
from database.db import get_connection

EMPLOYEE_ROLES = [
    "طبيب أسنان",
    "أخصائي / استشاري",
    "تمريض / مساعد طبيب",
    "استقبال وإدارة",
    "فني معمل / أشعة",
    "خدمات ومعاونون",
]

SALARY_TYPES = [
    "ثابت",
    "نسبة / عمولة",
    "ثابت + عمولة",
]

PAYOUT_TYPES = [
    "راتب",
    "سلفة",
    "عمولة",
    "مكافأة",
]


class EmployeesPage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_employee_id = None
        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        title = QLabel("إدارة الأطباء والموظفين والمستحقات")
        title.setStyleSheet("font-size: 22px; font-weight: bold; padding: 4px;")
        root.addWidget(title)

        subtitle = QLabel(
            "تسجيل بيانات الأطباء والطاقم الإداري والتمريضي، متابعة الرواتب والعمولات، وصرف المستحقات"
        )
        subtitle.setStyleSheet("color: #777;")
        root.addWidget(subtitle)

        kpi = QGridLayout()
        self.kpi_total = self._kpi_card("إجمالي الفريق النشط", "0")
        self.kpi_doctors = self._kpi_card("الأطباء والتخصصات", "0")
        self.kpi_staff = self._kpi_card("التمريض والإدارة", "0")
        self.kpi_salaries = self._kpi_card("إجمالي الرواتب الثابتة", f"0.00 {CURRENCY}")
        kpi.addWidget(self.kpi_total, 0, 0)
        kpi.addWidget(self.kpi_doctors, 0, 1)
        kpi.addWidget(self.kpi_staff, 0, 2)
        kpi.addWidget(self.kpi_salaries, 0, 3)
        root.addLayout(kpi)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)

        self._build_employees_tab()
        self._build_payouts_tab()

    def _kpi_card(self, label, val):
        box = QGroupBox(label)
        lay = QVBoxLayout(box)
        lbl = QLabel(val)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size: 16px; font-weight: bold; padding: 6px;")
        lay.addWidget(lbl)
        box._val = lbl
        return box

    def _build_employees_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        form_box = QGroupBox("بيانات الموظف / الطبيب")
        form = QFormLayout(form_box)

        self.emp_code = QLineEdit()
        self.emp_code.setPlaceholderText("مثال: EMP-001")
        self.emp_name = QLineEdit()
        self.emp_name.setPlaceholderText("الاسم الكامل")

        self.emp_role = QComboBox()
        self.emp_role.setEditable(True)
        self.emp_role.addItems(EMPLOYEE_ROLES)

        self.emp_specialty = QLineEdit()
        self.emp_specialty.setPlaceholderText("مثال: علاج جذور، تقويم، تركيبات...")

        self.emp_phone = QLineEdit()
        self.emp_phone.setPlaceholderText("رقم الهاتف")

        self.emp_salary_type = QComboBox()
        self.emp_salary_type.addItems(SALARY_TYPES)

        self.emp_base_salary = QDoubleSpinBox()
        self.emp_base_salary.setRange(0, 10_000_000)
        self.emp_base_salary.setDecimals(2)

        self.emp_commission = QDoubleSpinBox()
        self.emp_commission.setRange(0, 100)
        self.emp_commission.setDecimals(2)

        self.emp_hire_date = QDateEdit()
        self.emp_hire_date.setCalendarPopup(True)
        self.emp_hire_date.setDisplayFormat("yyyy-MM-dd")
        self.emp_hire_date.setDate(QDate.currentDate())

        self.emp_notes = QLineEdit()

        form.addRow("الكود الوظيفي:", self.emp_code)
        form.addRow("الاسم الكامل:", self.emp_name)
        form.addRow("الدور / الفئة:", self.emp_role)
        form.addRow("التخصص:", self.emp_specialty)
        form.addRow("الهاتف:", self.emp_phone)
        form.addRow("نظام المرتب:", self.emp_salary_type)
        form.addRow("الراتب الأساسي:", self.emp_base_salary)
        form.addRow("نسبة العمولة (%):", self.emp_commission)
        form.addRow("تاريخ التعيين:", self.emp_hire_date)
        form.addRow("ملاحظات:", self.emp_notes)

        btns = QHBoxLayout()
        save_btn = QPushButton("حفظ البيانات")
        save_btn.clicked.connect(self.save_employee)
        clear_btn = QPushButton("جديد")
        clear_btn.clicked.connect(self.clear_employee_form)
        archive_btn = QPushButton("أرشفة الموظف")
        archive_btn.clicked.connect(self.archive_employee)
        btns.addWidget(save_btn)
        btns.addWidget(clear_btn)
        btns.addWidget(archive_btn)
        btns.addStretch()
        form.addRow(btns)
        lay.addWidget(form_box)

        filter_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("بحث بالكود أو الاسم أو التخصص أو الهاتف...")
        self.search_input.textChanged.connect(self._load_employees)

        self.role_filter = QComboBox()
        self.role_filter.addItem("كل الأدوار", "")
        for r in EMPLOYEE_ROLES:
            self.role_filter.addItem(r, r)
        self.role_filter.currentIndexChanged.connect(self._load_employees)

        filter_row.addWidget(self.search_input, 3)
        filter_row.addWidget(self.role_filter, 1)
        lay.addLayout(filter_row)

        self.employees_table = QTableWidget(0, 8)
        self.employees_table.setHorizontalHeaderLabels([
            "الكود",
            "الاسم",
            "الدور",
            "التخصص",
            "الهاتف",
            "النظام",
            "الراتب الأساسي",
            "العمولة %",
        ])
        self.employees_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.employees_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.employees_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.employees_table.cellClicked.connect(self.on_employee_clicked)
        lay.addWidget(self.employees_table, 1)

        self.tabs.addTab(tab, "الأطباء والموظفون")

    def _build_payouts_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        form_box = QGroupBox("تسجيل صرف مستحقات / سلفة")
        form = QFormLayout(form_box)

        self.payout_employee = QComboBox()
        self.payout_type = QComboBox()
        self.payout_type.addItems(PAYOUT_TYPES)

        self.payout_date = QDateEdit()
        self.payout_date.setCalendarPopup(True)
        self.payout_date.setDisplayFormat("yyyy-MM-dd")
        self.payout_date.setDate(QDate.currentDate())

        self.payout_amount = QDoubleSpinBox()
        self.payout_amount.setRange(0.01, 10_000_000)
        self.payout_amount.setDecimals(2)
        self.payout_amount.setValue(100)

        self.payout_ref = QLineEdit()
        self.payout_account = QComboBox()
        self.payout_post_treasury = QCheckBox(
            "ترحيل الصرف كمصروف في الخزينة المحددة (اختياري)"
        )
        self.payout_notes = QTextEdit()
        self.payout_notes.setMaximumHeight(65)

        form.addRow("الموظف / الطبيب:", self.payout_employee)
        form.addRow("نوع الصرف:", self.payout_type)
        form.addRow("تاريخ الصرف:", self.payout_date)
        form.addRow("المبلغ:", self.payout_amount)
        form.addRow("رقم مرجعي:", self.payout_ref)
        form.addRow("الخزينة:", self.payout_account)
        form.addRow("", self.payout_post_treasury)
        form.addRow("ملاحظات:", self.payout_notes)

        save_payout = QPushButton("تسجيل الصرف")
        save_payout.clicked.connect(self.record_payout)
        form.addRow(save_payout)
        lay.addWidget(form_box)

        self.payouts_table = QTableWidget(0, 6)
        self.payouts_table.setHorizontalHeaderLabels([
            "التاريخ",
            "الكود",
            "الاسم",
            "النوع",
            "المبلغ",
            "المرجع",
        ])
        self.payouts_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.payouts_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        lay.addWidget(self.payouts_table, 1)

        self.tabs.addTab(tab, "المستحقات والرواتب")

    def refresh_all(self):
        self._load_combos()
        self._load_employees()
        self._load_payouts()
        self._update_kpis()

    def _load_combos(self):
        current_emp_id = self.payout_employee.currentData()
        self.payout_employee.clear()
        self.payout_account.clear()

        with get_connection() as conn:
            employees = conn.execute(
                """
                SELECT id, emp_code, full_name, role, base_salary
                FROM employees
                WHERE is_active = 1
                ORDER BY full_name
                """
            ).fetchall()
            accounts = conn.execute(
                """
                SELECT id, name
                FROM treasury_accounts
                WHERE is_active = 1
                ORDER BY id
                """
            ).fetchall()

        for emp in employees:
            lbl = f"{emp['full_name']} ({emp['emp_code']}) - {emp['role']}"
            self.payout_employee.addItem(lbl, emp["id"])

        if current_emp_id is not None:
            idx = self.payout_employee.findData(current_emp_id)
            if idx >= 0:
                self.payout_employee.setCurrentIndex(idx)

        for acc in accounts:
            self.payout_account.addItem(acc["name"], acc["id"])

    def clear_employee_form(self):
        self.selected_employee_id = None
        self.emp_code.clear()
        self.emp_name.clear()
        self.emp_role.setCurrentIndex(0)
        self.emp_specialty.clear()
        self.emp_phone.clear()
        self.emp_salary_type.setCurrentIndex(0)
        self.emp_base_salary.setValue(0)
        self.emp_commission.setValue(0)
        self.emp_hire_date.setDate(QDate.currentDate())
        self.emp_notes.clear()

    def save_employee(self):
        code = self.emp_code.text().strip()
        name = self.emp_name.text().strip()
        if not code or not name:
            QMessageBox.warning(self, "تنبيه", "أدخل الكود الوظيفي والاسم الكامل.")
            return

        role = self.emp_role.currentText().strip() or "موظف"
        specialty = self.emp_specialty.text().strip()
        phone = self.emp_phone.text().strip()
        salary_type = self.emp_salary_type.currentText()
        base_salary = float(self.emp_base_salary.value())
        commission = float(self.emp_commission.value())
        hire_date = self.emp_hire_date.date().toString("yyyy-MM-dd")
        notes = self.emp_notes.text().strip()

        try:
            with get_connection() as conn:
                if self.selected_employee_id is not None:
                    conn.execute(
                        """
                        UPDATE employees
                        SET emp_code=?, full_name=?, role=?, specialty=?, phone=?,
                            salary_type=?, base_salary=?, commission_percent=?,
                            hire_date=?, notes=?, updated_at=CURRENT_TIMESTAMP
                        WHERE id=?
                        """,
                        (
                            code, name, role, specialty, phone,
                            salary_type, base_salary, commission,
                            hire_date, notes, self.selected_employee_id,
                        ),
                    )
                    msg = "تم تحديث بيانات الموظف."
                else:
                    conn.execute(
                        """
                        INSERT INTO employees (
                            emp_code, full_name, role, specialty, phone,
                            salary_type, base_salary, commission_percent,
                            hire_date, notes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            code, name, role, specialty, phone,
                            salary_type, base_salary, commission,
                            hire_date, notes,
                        ),
                    )
                    msg = "تم إضافة الموظف بنجاح."
                conn.commit()

            self.clear_employee_form()
            self.refresh_all()
            QMessageBox.information(self, "تم", msg)
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر حفظ البيانات:\n{exc}")

    def archive_employee(self):
        if self.selected_employee_id is None:
            QMessageBox.warning(self, "تنبيه", "اختر موظفًا من الجدول أولًا.")
            return
        try:
            with get_connection() as conn:
                conn.execute(
                    """
                    UPDATE employees
                    SET is_active = 0, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (self.selected_employee_id,),
                )
                conn.commit()
            self.clear_employee_form()
            self.refresh_all()
            QMessageBox.information(self, "تم", "تمت أرشفة الموظف.")
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر أرشفة الموظف:\n{exc}")

    def on_employee_clicked(self, row, _col):
        code_item = self.employees_table.item(row, 0)
        if not code_item:
            return
        emp_id = code_item.data(Qt.ItemDataRole.UserRole)
        with get_connection() as conn:
            r = conn.execute(
                "SELECT * FROM employees WHERE id = ?", (emp_id,)
            ).fetchone()
        if not r:
            return
        self.selected_employee_id = r["id"]
        self.emp_code.setText(r["emp_code"] or "")
        self.emp_name.setText(r["full_name"] or "")
        self.emp_role.setCurrentText(r["role"] or "موظف")
        self.emp_specialty.setText(r["specialty"] or "")
        self.emp_phone.setText(r["phone"] or "")
        self.emp_salary_type.setCurrentText(r["salary_type"] or "ثابت")
        self.emp_base_salary.setValue(float(r["base_salary"] or 0))
        self.emp_commission.setValue(float(r["commission_percent"] or 0))
        if r["hire_date"]:
            d = QDate.fromString(r["hire_date"], "yyyy-MM-dd")
            if d.isValid():
                self.emp_hire_date.setDate(d)
        self.emp_notes.setText(r["notes"] or "")

    def _load_employees(self):
        search = f"%{self.search_input.text().strip()}%"
        role_val = self.role_filter.currentData() or ""

        sql = """
            SELECT *
            FROM employees
            WHERE is_active = 1
              AND (
                  emp_code LIKE ?
                  OR full_name LIKE ?
                  OR COALESCE(specialty, '') LIKE ?
                  OR COALESCE(phone, '') LIKE ?
              )
        """
        params = [search, search, search, search]
        if role_val:
            sql += " AND role = ?"
            params.append(role_val)
        sql += " ORDER BY full_name"

        with get_connection() as conn:
            rows = conn.execute(sql, params).fetchall()

        self.employees_table.setRowCount(0)
        for r in rows:
            row = self.employees_table.rowCount()
            self.employees_table.insertRow(row)
            vals = [
                r["emp_code"],
                r["full_name"],
                r["role"] or "",
                r["specialty"] or "",
                r["phone"] or "",
                r["salary_type"] or "",
                f"{float(r['base_salary'] or 0):.2f}",
                f"{float(r['commission_percent'] or 0):.1f}%",
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, r["id"])
                self.employees_table.setItem(row, col, item)

    def record_payout(self):
        emp_id = self.payout_employee.currentData()
        if emp_id is None:
            QMessageBox.warning(self, "تنبيه", "أضف موظفًا نشطًا أولًا.")
            return

        payout_type = self.payout_type.currentText()
        payout_date = self.payout_date.date().toString("yyyy-MM-dd")
        amount = float(self.payout_amount.value())
        ref = self.payout_ref.text().strip()
        notes = self.payout_notes.toPlainText().strip()

        if self.payout_post_treasury.isChecked() and self.payout_account.currentData() is None:
            QMessageBox.warning(
                self, "لا توجد خزينة",
                "اختر خزينة نشطة أو ألغِ خيار الترحيل إلى الخزينة."
            )
            return

        try:
            with get_connection() as conn:
                emp = conn.execute(
                    "SELECT id, full_name FROM employees WHERE id = ?",
                    (emp_id,),
                ).fetchone()
                if not emp:
                    return

                cur = conn.execute(
                    """
                    INSERT INTO employee_payouts (
                        employee_id, payout_date, payout_type, amount,
                        reference_number, notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (emp_id, payout_date, payout_type, amount, ref, notes),
                )
                payout_id = cur.lastrowid

                if self.payout_post_treasury.isChecked():
                    acc_id = self.payout_account.currentData()
                    if acc_id and amount > 0:
                        conn.execute(
                            """
                            INSERT INTO treasury_transactions (
                                account_id, tx_date, tx_type, category, amount,
                                reference_number, source_module, source_id, description
                            )
                            VALUES (?, ?, 'مصروف', 'رواتب وأجور', ?, ?, 'employees', ?, ?)
                            """,
                            (
                                acc_id,
                                payout_date,
                                -amount,
                                ref,
                                payout_id,
                                f"صرف {payout_type}: {emp['full_name']}",
                            ),
                        )

                conn.commit()

            self.payout_ref.clear()
            self.payout_notes.clear()
            self.payout_post_treasury.setChecked(False)
            self.refresh_all()
            QMessageBox.information(self, "تم", "تم تسجيل الصرف بنجاح.")
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر تسجيل الصرف:\n{exc}")

    def _load_payouts(self):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT p.payout_date, e.emp_code, e.full_name,
                       p.payout_type, p.amount, p.reference_number
                FROM employee_payouts p
                INNER JOIN employees e ON e.id = p.employee_id
                ORDER BY p.id DESC
                LIMIT 200
                """
            ).fetchall()

        self.payouts_table.setRowCount(0)
        for r in rows:
            row = self.payouts_table.rowCount()
            self.payouts_table.insertRow(row)
            vals = [
                r["payout_date"],
                r["emp_code"],
                r["full_name"],
                r["payout_type"],
                f"{float(r['amount'] or 0):.2f}",
                r["reference_number"] or "",
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.payouts_table.setItem(row, col, item)

    def _update_kpis(self):
        with get_connection() as conn:
            total = conn.execute(
                "SELECT COUNT(*) AS c FROM employees WHERE is_active = 1"
            ).fetchone()["c"]
            doctors = conn.execute(
                """
                SELECT COUNT(*) AS c
                FROM employees
                WHERE is_active = 1 AND role LIKE '%طبيب%' OR role LIKE '%أخصائي%' OR role LIKE '%استشاري%'
                """
            ).fetchone()["c"]
            salaries = conn.execute(
                """
                SELECT COALESCE(SUM(base_salary), 0) AS s
                FROM employees
                WHERE is_active = 1
                """
            ).fetchone()["s"]

        staff = max(0, int(total) - int(doctors))
        self.kpi_total._val.setText(str(total))
        self.kpi_doctors._val.setText(str(doctors))
        self.kpi_staff._val.setText(str(staff))
        self.kpi_salaries._val.setText(f"{float(salaries or 0):.2f} {CURRENCY}")
