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
                r["policy_number"],
                r["member_id"] or "",
                f"{float(r['annual_limit'] or 0):.2f}",
                r["expiry_date"] or "",
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.policies_table.setItem(row, col, item)

    def save_claim(self):
        inv_data = self.claim_invoice.currentData()
        cid = self.claim_company.currentData()
        cnum = self.claim_number.text().strip()
        if not inv_data or not cid or not cnum:
            QMessageBox.warning(
                self, "تنبيه", "اختر الفاتورة والشركة وأدخل رقم المطالبة."
            )
            return
        inv_id, patient_id, inv_total = inv_data
        claimed = self.claim_amount.value() or inv_total
        approved = self.claim_approved.value()
        share = max(0.0, float(inv_total) - float(approved))
        status = self.claim_status.currentText()
        cdate = self.claim_date.date().toString("yyyy-MM-dd")
        try:
            with get_connection() as conn:
                if self.selected_claim_id:
                    conn.execute(
                        """
                        UPDATE insurance_claims
                        SET company_id=?, claim_date=?, claimed_amount=?, approved_amount=?,
                            patient_share=?, status=?, notes=?, updated_at=CURRENT_TIMESTAMP
                        WHERE id=?
                    """,
                        (
                            cid,
                            cdate,
                            claimed,
                            approved,
                            share,
                            status,
                            self.claim_notes.text().strip(),
                            self.selected_claim_id,
                        ),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO insurance_claims (
                            claim_number, invoice_id, patient_id, company_id,
                            claim_date, claimed_amount, approved_amount, patient_share,
                            status, notes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                        (
                            cnum,
                            inv_id,
                            patient_id,
                            cid,
                            cdate,
                            claimed,
                            approved,
                            share,
                            status,
                            self.claim_notes.text().strip(),
                        ),
                    )
                conn.commit()
            self.selected_claim_id = None
            self.claim_number.clear()
            self.refresh_all()
            QMessageBox.information(self, "تم", "تم حفظ المطالبة.")
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر حفظ المطالبة:\n{exc}")

    def on_claim_clicked(self, row, _col):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM insurance_claims ORDER BY id DESC"
            ).fetchall()
        if row < len(rows):
            r = rows[row]
            self.selected_claim_id = r["id"]
            self.claim_number.setText(r["claim_number"] or "")
            self.claim_amount.setValue(float(r["claimed_amount"] or 0))
            self.claim_approved.setValue(float(r["approved_amount"] or 0))
            self.claim_status.setCurrentText(r["status"] or "مقدمة")
            self.claim_notes.setText(r["notes"] or "")

    def settle_claim_to_treasury(self):
        if not self.selected_claim_id:
            QMessageBox.warning(self, "تنبيه", "اختر مطالبة من الجدول أولاً.")
            return
        try:
            with get_connection() as conn:
                claim = conn.execute(
                    "SELECT * FROM insurance_claims WHERE id=?",
                    (self.selected_claim_id,),
                ).fetchone()
                if not claim:
                    return
                approved = float(claim["approved_amount"] or 0)
                if approved <= 0:
                    QMessageBox.warning(
                        self, "تنبيه", "أدخل مبلغاً معتمداً أكبر من صفر قبل التسوية."
                    )
                    return
                acc = conn.execute(
                    "SELECT id FROM treasury_accounts ORDER BY id LIMIT 1"
                ).fetchone()
                if acc:
                    exists = conn.execute(
                        """
                        SELECT 1 FROM treasury_transactions
                        WHERE source_module='insurance_claims' AND source_id=?
                    """,
                        (claim["id"],),
                    ).fetchone()
                    if not exists:
                        conn.execute(
                            """
                            INSERT INTO treasury_transactions (
                                account_id, tx_date, tx_type, category, amount,
                                reference_number, source_module, source_id, description
                            )
                            VALUES (?, date('now'), 'إيراد', 'تحصيل تأمين', ?, ?,
                                    'insurance_claims', ?, ?)
                        """,
                            (
                                acc["id"],
                                approved,
                                claim["claim_number"],
                                claim["id"],
                                f"تسوية مطالبة تأمين {claim['claim_number']}",
                            ),
                        )
                conn.execute(
                    """
                    UPDATE insurance_claims
                    SET status='مسواة', settlement_date=date('now'),
                        updated_at=CURRENT_TIMESTAMP
                    WHERE id=?
                """,
                    (claim["id"],),
                )
                conn.commit()
            self.refresh_all()
            QMessageBox.information(
                self, "تم", "تمت تسوية المطالبة وترحيل المبلغ للخزينة."
            )
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر التسوية:\n{exc}")

    def _load_claims(self):
        self.claims_table.setRowCount(0)
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT cl.claim_number, i.invoice_number, p.full_name,
                       c.name AS comp_name, cl.claimed_amount,
                       cl.approved_amount, cl.status
                FROM insurance_claims cl
                INNER JOIN invoices i ON i.id = cl.invoice_id
                INNER JOIN patients p ON p.id = cl.patient_id
                INNER JOIN insurance_companies c ON c.id = cl.company_id
                ORDER BY cl.id DESC
            """
            ).fetchall()
        for r in rows:
            row = self.claims_table.rowCount()
            self.claims_table.insertRow(row)
            vals = [
                r["claim_number"],
                r["invoice_number"],
                r["full_name"],
                r["comp_name"],
                f"{float(r['claimed_amount'] or 0):.2f}",
                f"{float(r['approved_amount'] or 0):.2f}",
                r["status"],
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.claims_table.setItem(row, col, item)

    def _update_kpis(self):
        with get_connection() as conn:
            comp_cnt = conn.execute(
                "SELECT COUNT(*) AS c FROM insurance_companies WHERE is_active=1"
            ).fetchone()["c"]
            pol_cnt = conn.execute(
                "SELECT COUNT(*) AS c FROM patient_insurance_policies WHERE is_active=1"
            ).fetchone()["c"]
            claimed = conn.execute(
                "SELECT COALESCE(SUM(claimed_amount), 0) AS s FROM insurance_claims"
            ).fetchone()["s"]
            approved = conn.execute(
                """
                SELECT COALESCE(SUM(approved_amount), 0) AS s
                FROM insurance_claims
                WHERE status IN ('معتمدة', 'مسواة')
            """
            ).fetchone()["s"]
        self.kpi_companies._val.setText(str(comp_cnt))
        self.kpi_policies._val.setText(str(pol_cnt))
        self.kpi_claimed._val.setText(f"{float(claimed or 0):.2f} {CURRENCY}")
        self.kpi_approved._val.setText(f"{float(approved or 0):.2f} {CURRENCY}")
