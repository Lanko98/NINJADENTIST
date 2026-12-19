"""Ninja Dentist - Insurance Companies, Policies & Claims Module."""

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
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
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from config import CURRENCY
from database.db import get_connection

CLAIM_STATUSES = [
    "مقدمة",
    "قيد المراجعة",
    "معتمدة جزئياً",
    "معتمدة",
    "مرفوضة",
    "مسواة",
]


class InsurancePage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_company_id = None
        self.selected_claim_id = None
        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        title = QLabel("إدارة التعاقدات وشركات التأمين والمطالبات")
        title.setStyleSheet("font-size: 22px; font-weight: bold; padding: 4px;")
        root.addWidget(title)

        subtitle = QLabel(
            "تعريف شركات التأمين، ربط وثائق المرضى، وإصدار ومتابعة وتسوية المطالبات"
        )
        subtitle.setStyleSheet("color: #777;")
        root.addWidget(subtitle)

        kpi = QGridLayout()
        self.kpi_companies = self._kpi_card("شركات التأمين النشطة", "0")
        self.kpi_policies = self._kpi_card("الوثائق المسجلة", "0")
        self.kpi_claimed = self._kpi_card("إجمالي المطالبات", f"0.00 {CURRENCY}")
        self.kpi_approved = self._kpi_card("المعتمد / المسوى", f"0.00 {CURRENCY}")
        kpi.addWidget(self.kpi_companies, 0, 0)
        kpi.addWidget(self.kpi_policies, 0, 1)
        kpi.addWidget(self.kpi_claimed, 0, 2)
        kpi.addWidget(self.kpi_approved, 0, 3)
        root.addLayout(kpi)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)

        self._build_companies_tab()
        self._build_policies_tab()
        self._build_claims_tab()

    def _kpi_card(self, label, val):
        box = QGroupBox(label)
        lay = QVBoxLayout(box)
        lbl = QLabel(val)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size: 16px; font-weight: bold; padding: 6px;")
        lay.addWidget(lbl)
        box._val = lbl
        return box

    def _build_companies_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)
        form_box = QGroupBox("بيانات شركة التأمين / التعاقد")
        form = QFormLayout(form_box)

        self.comp_name = QLineEdit()
        self.comp_code = QLineEdit()
        self.comp_phone = QLineEdit()
        self.comp_coverage = QDoubleSpinBox()
        self.comp_coverage.setRange(0, 100)
        self.comp_coverage.setValue(80)
        self.comp_discount = QDoubleSpinBox()
        self.comp_discount.setRange(0, 100)
        self.comp_terms = QSpinBox()
        self.comp_terms.setRange(0, 365)
        self.comp_terms.setValue(30)
        self.comp_notes = QLineEdit()

        form.addRow("اسم الشركة:", self.comp_name)
        form.addRow("كود التعاقد:", self.comp_code)
        form.addRow("الهاتف:", self.comp_phone)
        form.addRow("نسبة التغطية (%):", self.comp_coverage)
        form.addRow("نسبة الخصم (%):", self.comp_discount)
        form.addRow("مدة السداد (أيام):", self.comp_terms)
        form.addRow("ملاحظات:", self.comp_notes)

        btns = QHBoxLayout()
        save_btn = QPushButton("حفظ الشركة")
        save_btn.clicked.connect(self.save_company)
        clear_btn = QPushButton("جديد")
        clear_btn.clicked.connect(self.clear_company_form)
        btns.addWidget(save_btn)
        btns.addWidget(clear_btn)
        btns.addStretch()
        form.addRow(btns)
        lay.addWidget(form_box)

        self.companies_table = QTableWidget(0, 6)
        self.companies_table.setHorizontalHeaderLabels(
            ["الاسم", "الكود", "الهاتف", "التغطية %", "الخصم %", "السداد (يوم)"]
        )
        self.companies_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.companies_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.companies_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.companies_table.cellClicked.connect(self.on_company_clicked)
        lay.addWidget(self.companies_table, 1)
        self.tabs.addTab(tab, "شركات التأمين")

    def _build_policies_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)
        form_box = QGroupBox("ربط وثيقة تأمين لمريض")
        form = QFormLayout(form_box)

        self.pol_patient = QComboBox()
        self.pol_company = QComboBox()
        self.pol_number = QLineEdit()
        self.pol_member = QLineEdit()
        self.pol_limit = QDoubleSpinBox()
        self.pol_limit.setRange(0, 10_000_000)
        self.pol_expiry = QDateEdit()
        self.pol_expiry.setCalendarPopup(True)
        self.pol_expiry.setDisplayFormat("yyyy-MM-dd")
        self.pol_expiry.setDate(QDate.currentDate().addYears(1))

        form.addRow("المريض:", self.pol_patient)
        form.addRow("شركة التأمين:", self.pol_company)
        form.addRow("رقم الوثيقة:", self.pol_number)
        form.addRow("رقم العضوية:", self.pol_member)
        form.addRow("الحد السنوي:", self.pol_limit)
        form.addRow("تاريخ الانتهاء:", self.pol_expiry)

        save_pol = QPushButton("حفظ الوثيقة")
        save_pol.clicked.connect(self.save_policy)
        form.addRow(save_pol)
        lay.addWidget(form_box)

        self.policies_table = QTableWidget(0, 6)
        self.policies_table.setHorizontalHeaderLabels(
            ["المريض", "الشركة", "رقم الوثيقة", "العضوية", "الحد السنوي", "الانتهاء"]
        )
        self.policies_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.policies_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        lay.addWidget(self.policies_table, 1)
        self.tabs.addTab(tab, "وثائق المرضى")

    def _build_claims_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)
        form_box = QGroupBox("إصدار / تحديث مطالبة تأمين")
        form = QFormLayout(form_box)

        self.claim_invoice = QComboBox()
        self.claim_company = QComboBox()
        self.claim_number = QLineEdit()
        self.claim_date = QDateEdit()
        self.claim_date.setCalendarPopup(True)
        self.claim_date.setDisplayFormat("yyyy-MM-dd")
        self.claim_date.setDate(QDate.currentDate())
        self.claim_amount = QDoubleSpinBox()
        self.claim_amount.setRange(0, 10_000_000)
        self.claim_approved = QDoubleSpinBox()
        self.claim_approved.setRange(0, 10_000_000)
        self.claim_status = QComboBox()
        self.claim_status.addItems(CLAIM_STATUSES)
        self.claim_notes = QLineEdit()

        form.addRow("الفاتورة:", self.claim_invoice)
        form.addRow("شركة التأمين:", self.claim_company)
        form.addRow("رقم المطالبة:", self.claim_number)
        form.addRow("تاريخ المطالبة:", self.claim_date)
        form.addRow("قيمة المطالبة:", self.claim_amount)
        form.addRow("المبلغ المعتمد:", self.claim_approved)
        form.addRow("الحالة:", self.claim_status)
        form.addRow("ملاحظات:", self.claim_notes)

        btns = QHBoxLayout()
        create_btn = QPushButton("حفظ المطالبة")
        create_btn.clicked.connect(self.save_claim)
        settle_btn = QPushButton("تسوية واعتماد في الخزينة")
        settle_btn.clicked.connect(self.settle_claim_to_treasury)
        btns.addWidget(create_btn)
        btns.addWidget(settle_btn)
        btns.addStretch()
        form.addRow(btns)
        lay.addWidget(form_box)

        self.claims_table = QTableWidget(0, 7)
        self.claims_table.setHorizontalHeaderLabels(
            ["رقم المطالبة", "الفاتورة", "المريض", "الشركة", "المطالبة", "المعتمد", "الحالة"]
        )
        self.claims_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.claims_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.claims_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.claims_table.cellClicked.connect(self.on_claim_clicked)
        lay.addWidget(self.claims_table, 1)
        self.tabs.addTab(tab, "المطالبات")

    def refresh_all(self):
        self._load_combos()
        self._load_companies()
        self._load_policies()
        self._load_claims()
        self._update_kpis()

    def _load_combos(self):
        self.pol_patient.clear()
        self.pol_company.clear()
        self.claim_company.clear()
        self.claim_invoice.clear()

        with get_connection() as conn:
            patients = conn.execute(
                "SELECT id, full_name FROM patients WHERE is_active = 1 ORDER BY full_name"
            ).fetchall()
            companies = conn.execute(
                "SELECT id, name, coverage_percent FROM insurance_companies WHERE is_active = 1 ORDER BY name"
            ).fetchall()
            invoices = conn.execute(
                """
                SELECT i.id, i.invoice_number, i.total_amount, p.full_name, i.patient_id
                FROM invoices i INNER JOIN patients p ON p.id = i.patient_id
                ORDER BY i.id DESC LIMIT 200
            """
            ).fetchall()

        for pt in patients:
            self.pol_patient.addItem(pt["full_name"], pt["id"])
        for c in companies:
            lbl = f"{c['name']} ({c['coverage_percent']}%)"
            self.pol_company.addItem(lbl, c["id"])
            self.claim_company.addItem(lbl, c["id"])
        for inv in invoices:
            lbl = (
                f"{inv['invoice_number']} - {inv['full_name']} "
                f"({float(inv['total_amount'] or 0):.2f})"
            )
            self.claim_invoice.addItem(
                lbl, (inv["id"], inv["patient_id"], float(inv["total_amount"] or 0))
            )

    def clear_company_form(self):
        self.selected_company_id = None
        self.comp_name.clear()
        self.comp_code.clear()
        self.comp_phone.clear()
        self.comp_coverage.setValue(80)
        self.comp_discount.setValue(0)
        self.comp_terms.setValue(30)
        self.comp_notes.clear()

    def save_company(self):
        name = self.comp_name.text().strip()
        if not name:
            QMessageBox.warning(self, "تنبيه", "أدخل اسم شركة التأمين.")
            return
        try:
            with get_connection() as conn:
                if self.selected_company_id:
                    conn.execute(
                        """
                        UPDATE insurance_companies
                        SET name=?, code=?, phone=?, coverage_percent=?, discount_percent=?,
                            payment_terms_days=?, notes=?, updated_at=CURRENT_TIMESTAMP
                        WHERE id=?
                    """,
                        (
                            name,
                            self.comp_code.text().strip(),
                            self.comp_phone.text().strip(),
                            self.comp_coverage.value(),
                            self.comp_discount.value(),
                            self.comp_terms.value(),
                            self.comp_notes.text().strip(),
                            self.selected_company_id,
                        ),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO insurance_companies (
                            name, code, phone, coverage_percent, discount_percent,
                            payment_terms_days, notes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                        (
                            name,
                            self.comp_code.text().strip(),
                            self.comp_phone.text().strip(),
                            self.comp_coverage.value(),
                            self.comp_discount.value(),
                            self.comp_terms.value(),
                            self.comp_notes.text().strip(),
                        ),
                    )
                conn.commit()
            self.clear_company_form()
            self.refresh_all()
            QMessageBox.information(self, "تم", "تم حفظ بيانات شركة التأمين.")
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر الحفظ:\n{exc}")

    def on_company_clicked(self, row, _col):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM insurance_companies WHERE is_active = 1 ORDER BY name"
            ).fetchall()
        if row < len(rows):
            r = rows[row]
            self.selected_company_id = r["id"]
            self.comp_name.setText(r["name"] or "")
            self.comp_code.setText(r["code"] or "")
            self.comp_phone.setText(r["phone"] or "")
            self.comp_coverage.setValue(float(r["coverage_percent"] or 0))
            self.comp_discount.setValue(float(r["discount_percent"] or 0))
            self.comp_terms.setValue(int(r["payment_terms_days"] or 30))
            self.comp_notes.setText(r["notes"] or "")

    def _load_companies(self):
        self.companies_table.setRowCount(0)
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM insurance_companies WHERE is_active = 1 ORDER BY name"
            ).fetchall()
        for r in rows:
            row = self.companies_table.rowCount()
            self.companies_table.insertRow(row)
            vals = [
                r["name"],
                r["code"] or "",
                r["phone"] or "",
                f"{r['coverage_percent']:.1f}%",
                f"{r['discount_percent']:.1f}%",
                str(r["payment_terms_days"]),
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.companies_table.setItem(row, col, item)

    def save_policy(self):
        pid = self.pol_patient.currentData()
        cid = self.pol_company.currentData()
        pnum = self.pol_number.text().strip()
        if not pid or not cid or not pnum:
            QMessageBox.warning(
                self, "تنبيه", "اختر المريض والشركة وأدخل رقم الوثيقة."
            )
            return
        try:
            with get_connection() as conn:
                conn.execute(
                    """
                    INSERT INTO patient_insurance_policies (
                        patient_id, company_id, policy_number, member_id,
                        annual_limit, expiry_date
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        pid,
                        cid,
                        pnum,
                        self.pol_member.text().strip(),
                        self.pol_limit.value(),
                        self.pol_expiry.date().toString("yyyy-MM-dd"),
                    ),
                )
                conn.commit()
            self.pol_number.clear()
            self.pol_member.clear()
            self.refresh_all()
            QMessageBox.information(self, "تم", "تم حفظ وثيقة التأمين.")
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر حفظ الوثيقة:\n{exc}")

    def _load_policies(self):
        self.policies_table.setRowCount(0)
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT p.full_name, c.name AS comp_name, pol.policy_number,
                       pol.member_id, pol.annual_limit, pol.expiry_date
                FROM patient_insurance_policies pol
                INNER JOIN patients p ON p.id = pol.patient_id
                INNER JOIN insurance_companies c ON c.id = pol.company_id
                ORDER BY pol.id DESC
            """
            ).fetchall()
        for r in rows:
            row = self.policies_table.rowCount()
            self.policies_table.insertRow(row)
            vals = [
                r["full_name"],
                r["comp_name"],
                r["policy_number
