"""Ninja Dentist - Patient Accounts & Financial Management Module."""

from datetime import datetime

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
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from config import CURRENCY
from database.db import get_connection

PAYMENT_METHODS = [
    "نقدي",
    "بطاقة بنكية",
    "تحويل بنكي",
    "محفظة إلكترونية",
    "تأمين طبي",
]


class FinancePage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_invoice_id = None
        self.build_ui()
        self.load_patients()
        self.refresh_all()

    # =========================================
    # USER INTERFACE
    # =========================================

    def build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(12)

        title = QLabel("الحسابات المالية وحسابات المرضى")
        title.setStyleSheet("font-size: 22px; font-weight: bold; padding: 4px;")
        main_layout.addWidget(title)

        subtitle = QLabel(
            "إصدار الفواتير، ربط خطط العلاج، تسجيل الدفعات، ومتابعة أرصدة المرضى"
        )
        subtitle.setStyleSheet("color: #777;")
        main_layout.addWidget(subtitle)

        # Patient selector & KPI summary cards
        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("المريض:"))

        self.patient_combo = QComboBox()
        self.patient_combo.setMinimumHeight(36)
        self.patient_combo.currentIndexChanged.connect(self.on_patient_changed)
        top_bar.addWidget(self.patient_combo, 2)

        self.reload_btn = QPushButton("تحديث البيانات")
        self.reload_btn.clicked.connect(self.refresh_all)
        top_bar.addWidget(self.reload_btn)

        main_layout.addLayout(top_bar)

        kpi_layout = QGridLayout()
        kpi_layout.setSpacing(10)

        self.billed_card = self._create_kpi_card("إجمالي الفواتير", f"0.00 {CURRENCY}")
        self.paid_card = self._create_kpi_card("إجمالي المدفوع", f"0.00 {CURRENCY}")
        self.balance_card = self._create_kpi_card("المتبقي على المريض", f"0.00 {CURRENCY}")

        kpi_layout.addWidget(self.billed_card, 0, 0)
        kpi_layout.addWidget(self.paid_card, 0, 1)
        kpi_layout.addWidget(self.balance_card, 0, 2)
        main_layout.addLayout(kpi_layout)

        # Tabs: Invoices / Payments / Statement
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_invoices_tab(), "الفواتير وبنودها")
        self.tabs.addTab(self._build_payments_tab(), "المدفوعات والتحصيل")
        self.tabs.addTab(self._build_statement_tab(), "كشف حساب المريض")
        main_layout.addWidget(self.tabs, 1)

    def _create_kpi_card(self, label_text, value_text):
        box = QGroupBox(label_text)
        layout = QVBoxLayout(box)
        val = QLabel(value_text)
        val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        val.setStyleSheet("font-size: 18px; font-weight: bold; padding: 6px;")
        layout.addWidget(val)
        box._value_label = val
        return box

    def _build_invoices_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        splitter = QSplitter(Qt.Orientation.Vertical)

        # Top: Create invoice form
        create_group = QGroupBox("إنشاء فاتورة جديدة")
        form = QFormLayout(create_group)

        self.plan_combo = QComboBox()
        self.plan_combo.setMinimumHeight(34)
        form.addRow("ربط بخطة علاج (اختياري):", self.plan_combo)

        self.import_plan_btn = QPushButton("استيراد بنود الخطة المحددة")
        self.import_plan_btn.clicked.connect(self.import_plan_items)
        form.addRow("", self.import_plan_btn)

        self.invoice_date = QDateEdit()
        self.invoice_date.setCalendarPopup(True)
        self.invoice_date.setDisplayFormat("yyyy-MM-dd")
        self.invoice_date.setDate(QDate.currentDate())
        form.addRow("تاريخ الفاتورة:", self.invoice_date)

        self.discount_input = QDoubleSpinBox()
        self.discount_input.setRange(0, 1_000_000)
        self.discount_input.setDecimals(2)
        self.discount_input.valueChanged.connect(self.recalculate_draft_total)
        form.addRow("الخصم:", self.discount_input)

        self.tax_input = QDoubleSpinBox()
        self.tax_input.setRange(0, 1_000_000)
        self.tax_input.setDecimals(2)
        self.tax_input.valueChanged.connect(self.recalculate_draft_total)
        form.addRow("الضريبة:", self.tax_input)

        # Draft items table
        item_bar = QHBoxLayout()
        self.tooth_input = QLineEdit()
        self.tooth_input.setPlaceholderText("السن (مثال: 16)")
        self.tooth_input.setMaximumWidth(110)

        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText("وصف الإجراء أو البند العلاجي")

        self.qty_input = QSpinBox()
        self.qty_input.setRange(1, 100)
        self.qty_input.setValue(1)

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 1_000_000)
        self.price_input.setDecimals(2)

        self.add_item_btn = QPushButton("إضافة بند")
        self.add_item_btn.clicked.connect(self.add_draft_item)

        self.remove_item_btn = QPushButton("حذف البند")
        self.remove_item_btn.clicked.connect(self.remove_draft_item)

        item_bar.addWidget(self.tooth_input)
        item_bar.addWidget(self.desc_input, 2)
        item_bar.addWidget(QLabel("الكمية:"))
        item_bar.addWidget(self.qty_input)
        item_bar.addWidget(QLabel("السعر:"))
        item_bar.addWidget(self.price_input)
        item_bar.addWidget(self.add_item_btn)
        item_bar.addWidget(self.remove_item_btn)
        form.addRow("بنود الفاتورة:", item_bar)

        self.draft_table = QTableWidget(0, 5)
        self.draft_table.setHorizontalHeaderLabels(
            ["السن", "الوصف", "الكمية", "سعر الوحدة", "الإجمالي"]
        )
        self.draft_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.draft_table.setMaximumHeight(150)
        form.addRow(self.draft_table)

        self.invoice_notes = QLineEdit()
        self.invoice_notes.setPlaceholderText("ملاحظات الفاتورة...")
        form.addRow("ملاحظات:", self.invoice_notes)

        save_row = QHBoxLayout()
        self.draft_total_label = QLabel(f"الإجمالي النهائي: 0.00 {CURRENCY}")
        self.draft_total_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.create_invoice_btn = QPushButton("إصدار وحفظ الفاتورة")
        self.create_invoice_btn.clicked.connect(self.create_invoice)
        save_row.addWidget(self.draft_total_label)
        save_row.addStretch()
        save_row.addWidget(self.create_invoice_btn)
        form.addRow(save_row)

        splitter.addWidget(create_group)

        # Bottom: Patient invoices list
        list_group = QGroupBox("فواتير المريض")
        list_layout = QVBoxLayout(list_group)

        self.invoices_table = QTableWidget(0, 6)
        self.invoices_table.setHorizontalHeaderLabels(
            ["رقم الفاتورة", "التاريخ", "الإجمالي", "المدفوع", "المتبقي", "الحالة"]
        )
        self.invoices_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.invoices_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.invoices_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.invoices_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.invoices_table.itemSelectionChanged.connect(self.on_invoice_selected)
        list_layout.addWidget(self.invoices_table)

        splitter.addWidget(list_group)
        layout.addWidget(splitter)
        return tab

    def _build_payments_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        form_group = QGroupBox("تسجيل دفعة على فاتورة")
        form = QFormLayout(form_group)

        self.payment_invoice_combo = QComboBox()
        self.payment_invoice_combo.setMinimumHeight(34)
        form.addRow("الفاتورة:", self.payment_invoice_combo)

        self.payment_date = QDateEdit()
        self.payment_date.setCalendarPopup(True)
        self.payment_date.setDisplayFormat("yyyy-MM-dd")
        self.payment_date.setDate(QDate.currentDate())
        form.addRow("تاريخ الدفع:", self.payment_date)

        self.payment_amount = QDoubleSpinBox()
        self.payment_amount.setRange(0.01, 1_000_000)
        self.payment_amount.setDecimals(2)
        form.addRow("المبلغ المدفوع:", self.payment_amount)

        self.payment_method = QComboBox()
        self.payment_method.addItems(PAYMENT_METHODS)
        form.addRow("طريقة الدفع:", self.payment_method)

        self.payment_ref = QLineEdit()
        self.payment_ref.setPlaceholderText("رقم إيصال / مرجع تحويلي (اختياري)")
        form.addRow("المرجع:", self.payment_ref)

        self.record_payment_btn = QPushButton("تسجيل الدفعة")
        self.record_payment_btn.clicked.connect(self.record_payment)
        form.addRow("", self.record_payment_btn)

        layout.addWidget(form_group)

        self.payments_table = QTableWidget(0, 5)
        self.payments_table.setHorizontalHeaderLabels(
            ["التاريخ", "رقم الفاتورة", "المبلغ", "الطريقة", "المرجع"]
        )
        self.payments_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.payments_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        layout.addWidget(self.payments_table, 1)
        return tab

    def _build_statement_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.statement_text = QTextEdit()
        self.statement_text.setReadOnly(True)
        layout.addWidget(self.statement_text, 1)

        btn_row = QHBoxLayout()
        self.refresh_stmt_btn = QPushButton("تحديث كشف الحساب")
        self.refresh_stmt_btn.clicked.connect(self.build_statement)
        btn_row.addStretch()
        btn_row.addWidget(self.refresh_stmt_btn)
        layout.addLayout(btn_row)
        return tab

    # =========================================
    # DATA LOADING & CALCULATIONS
    # =========================================

    def load_patients(self):
        current_id = self.patient_combo.currentData()
        self.patient_combo.blockSignals(True)
        self.patient_combo.clear()

        with get_connection() as conn:
            rows = conn.execute("""
                SELECT id, patient_code, full_name, phone
                FROM patients
                WHERE is_active = 1
                ORDER BY full_name
            """).fetchall()

        for r in rows:
            label = f"{r['full_name']} ({r['patient_code']})"
            if r["phone"]:
                label += f" - {r['phone']}"
            self.patient_combo.addItem(label, r["id"])

        if current_id is not None:
            idx = self.patient_combo.findData(current_id)
            if idx >= 0:
                self.patient_combo.setCurrentIndex(idx)

        self.patient_combo.blockSignals(False)

    def on_patient_changed(self):
        self.selected_invoice_id = None
        self.load_patient_plans()
        self.load_invoices_and_payments()
        self.build_statement()

    def refresh_all(self):
        self.load_patients()
        self.on_patient_changed()

    def load_patient_plans(self):
        self.plan_combo.clear()
        self.plan_combo.addItem("بدون ربط بخطة علاج", None)
        patient_id = self.patient_combo.currentData()
        if patient_id is None:
            return

        with get_connection() as conn:
            plans = conn.execute("""
                SELECT id, plan_title, status
                FROM treatment_plans
                WHERE patient_id = ?
                ORDER BY id DESC
            """, (patient_id,)).fetchall()

        for p in plans:
            self.plan_combo.addItem(f"{p['plan_title']} ({p['status']})", p["id"])

    def import_plan_items(self):
        plan_id = self.plan_combo.currentData()
        if plan_id is None:
            QMessageBox.information(self, "تنبيه", "اختر خطة علاج أولاً.")
            return

        with get_connection() as conn:
            items = conn.execute("""
                SELECT tooth_number, procedure_name, estimated_cost
                FROM treatment_plan_items
                WHERE plan_id = ?
                ORDER BY sequence, id
            """, (plan_id,)).fetchall()

        if not items:
            QMessageBox.information(self, "تنبيه", "لا توجد بنود في هذه الخطة.")
            return

        for it in items:
            self._append_draft_row(
                it["tooth_number"] or "",
                it["procedure_name"],
                1,
                float(it["estimated_cost"] or 0),
            )
        self.recalculate_draft_total()

    def add_draft_item(self):
        desc = self.desc_input.text().strip()
        if not desc:
            QMessageBox.warning(self, "بيانات ناقصة", "أدخل وصف البند.")
            return

        self._append_draft_row(
            self.tooth_input.text().strip(),
            desc,
            self.qty_input.value(),
            self.price_input.value(),
        )
        self.tooth_input.clear()
        self.desc_input.clear()
        self.qty_input.setValue(1)
        self.price_input.setValue(0)
        self.recalculate_draft_total()

    def _append_draft_row(self, tooth, desc, qty, price):
        row = self.draft_table.rowCount()
        self.draft_table.insertRow(row)
        total = qty * price
        vals = [tooth, desc, str(qty), f"{price:.2f}", f"{total:.2f}"]
        for col, v in enumerate(vals):
            item = QTableWidgetItem(v)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.draft_table.setItem(row, col, item)

    def remove_draft_item(self):
        row = self.draft_table.currentRow()
        if row >= 0:
            self.draft_table.removeRow(row)
            self.recalculate_draft_total()

    def recalculate_draft_total(self):
        subtotal = 0.0
        for row in range(self.draft_table.rowCount()):
            qty = float(self.draft_table.item(row, 2).text())
            price = float(self.draft_table.item(row, 3).text())
            line = qty * price
            self.draft_table.item(row, 4).setText(f"{line:.2f}")
            subtotal += line

        total = max(
            0.0,
            subtotal - self.discount_input.value() + self.tax_input.value(),
        )
        self.draft_total_label.setText(f"الإجمالي النهائي: {total:.2f} {CURRENCY}")
        return subtotal, total

    def create_invoice(self):
        patient_id = self.patient_combo.currentData()
        if patient_id is None:
            QMessageBox.warning(self, "تنبيه", "اختر مريضاً أولاً.")
            return

        if self.draft_table.rowCount() == 0:
            QMessageBox.warning(self, "بيانات ناقصة", "أضف بنداً واحداً على الأقل.")
            return

        subtotal, total = self.recalculate_draft_total()
        inv_date = self.invoice_date.date().toString("yyyy-MM-dd")
        inv_no = f"INV-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        plan_id = self.plan_combo.currentData()
        discount = self.discount_input.value()
        tax = self.tax_input.value()
        notes = self.invoice_notes.text().strip()

        try:
            with get_connection() as conn:
                cur = conn.execute("""
                    INSERT INTO invoices (
                        invoice_number, patient_id, treatment_plan_id,
                        invoice_date, subtotal, discount, tax_amount,
                        total_amount, status, notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'غير مدفوعة', ?)
                """, (
                    inv_no, patient_id, plan_id, inv_date,
                    subtotal, discount, tax, total, notes
                ))
                invoice_id = cur.lastrowid

                for row in range(self.draft_table.rowCount()):
                    tooth = self.draft_table.item(row, 0).text().strip()
                    desc = self.draft_table.item(row, 1).text().strip()
                    qty = int(float(self.draft_table.item(row, 2).text()))
                    price = float(self.draft_table.item(row, 3).text())
                    line_total = qty * price
                    conn.execute("""
                        INSERT INTO invoice_items (
                            invoice_id, tooth_number, item_description,
                            quantity, unit_price, line_total
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (invoice_id, tooth, desc, qty, price, line_total))

                conn.execute("""
                    INSERT INTO audit_log (action, module, record_id, details)
                    VALUES ('CREATE', 'finance_invoices', ?, ?)
                """, (invoice_id, f"إصدار فاتورة {inv_no} بقيمة {total:.2f}"))
                conn.commit()

            self.draft_table.setRowCount(0)
            self.discount_input.setValue(0)
            self.tax_input.setValue(0)
            self.invoice_notes.clear()
            self.recalculate_draft_total()
            self.load_invoices_and_payments()
            self.build_statement()
            QMessageBox.information(self, "تم الحفظ", f"تم إصدار الفاتورة {inv_no}.")
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر حفظ الفاتورة:\n{exc}")

    def load_invoices_and_payments(self):
        patient_id = self.patient_combo.currentData()
        self.invoices_table.setRowCount(0)
        self.payments_table.setRowCount(0)
        self.payment_invoice_combo.clear()

        if patient_id is None:
            self._update_kpis(0.0, 0.0)
            return

        with get_connection() as conn:
            invoices = conn.execute("""
                SELECT
                    i.id,
                    i.invoice_number,
                    i.invoice_date,
                    i.total_amount,
                    i.status,
                    COALESCE((
                        SELECT SUM(p.amount)
                        FROM payments p
                        WHERE p.invoice_id = i.id
                    ), 0) AS paid_amount
                FROM invoices i
                WHERE i.patient_id = ?
                ORDER BY i.id DESC
            """, (patient_id,)).fetchall()

            payments = conn.execute("""
                SELECT
                    p.payment_date,
                    i.invoice_number,
                    p.amount,
                    p.payment_method,
                    p.reference_number
                FROM payments p
                INNER JOIN invoices i ON i.id = p.invoice_id
                WHERE p.patient_id = ?
                ORDER BY p.id DESC
            """, (patient_id,)).fetchall()

        total_billed = 0.0
        total_paid = 0.0

        for inv in invoices:
            billed = float(inv["total_amount"] or 0)
            paid = float(inv["paid_amount"] or 0)
            rem = max(0.0, billed - paid)
            total_billed += billed
            total_paid += paid

            row = self.invoices_table.rowCount()
            self.invoices_table.insertRow(row)
            vals = [
                inv["invoice_number"],
                inv["invoice_date"],
                f"{billed:.2f}",
                f"{paid:.2f}",
                f"{rem:.2f}",
                inv["status"],
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, inv["id"])
                self.invoices_table.setItem(row, col, item)

            if rem > 0.005:
                self.payment_invoice_combo.addItem(
                    f"{inv['invoice_number']} (متبقي: {rem:.2f} {CURRENCY})",
                    inv["id"],
                )

        for pay in payments:
            row = self.payments_table.rowCount()
            self.payments_table.insertRow(row)
            vals = [
                pay["payment_date"],
                pay["invoice_number"],
                f"{float(pay['amount']):.2f}",
                pay["payment_method"],
                pay["reference_number"] or "",
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.payments_table.setItem(row, col, item)

        self._update_kpis(total_billed, total_paid)

    def _update_kpis(self, billed, paid):
        balance = max(0.0, billed - paid)
        self.billed_card._value_label.setText(f"{billed:.2f} {CURRENCY}")
        self.paid_card._value_label.setText(f"{paid:.2f} {CURRENCY}")
        self.balance_card._value_label.setText(f"{balance:.2f} {CURRENCY}")

    def on_invoice_selected(self):
        rows = self.invoices_table.selectionModel().selectedRows()
        if not rows:
            self.selected_invoice_id = None
            return
        inv_id = self.invoices_table.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)
        self.selected_invoice_id = inv_id
        idx = self.payment_invoice_combo.findData(inv_id)
        if idx >= 0:
            self.payment_invoice_combo.setCurrentIndex(idx)

    def record_payment(self):
        patient_id = self.patient_combo.currentData()
        invoice_id = self.payment_invoice_combo.currentData()
        amount = self.payment_amount.value()

        if patient_id is None or invoice_id is None:
            QMessageBox.warning(self, "تنبيه", "لا توجد فاتورة مستحقة للدفع.")
            return
        if amount <= 0:
            QMessageBox.warning(self, "تنبيه", "أدخل مبلغاً صحيحاً.")
            return

        pay_date = self.payment_date.date().toString("yyyy-MM-dd")
        method = self.payment_method.currentText()
        ref = self.payment_ref.text().strip()

        try:
            with get_connection() as conn:
                # Lock the SQLite write transaction before calculating the balance.
                # This prevents two payment operations from using the same old balance.
                conn.execute("BEGIN IMMEDIATE")

                inv = conn.execute(
                    "SELECT patient_id, total_amount, invoice_number FROM invoices WHERE id = ?",
                    (invoice_id,),
                ).fetchone()
                if inv is None:
                    QMessageBox.warning(self, "فاتورة غير موجودة", "الفاتورة المحددة لم تعد موجودة.")
                    conn.rollback()
                    return

                if int(inv["patient_id"]) != int(patient_id):
                    QMessageBox.warning(
                        self, "عدم تطابق البيانات",
                        "الفاتورة المحددة لا تخص المريض المختار. اختر فاتورة المريض الصحيح.",
                    )
                    conn.rollback()
                    return

                treasury_account = conn.execute(
                    "SELECT id FROM treasury_accounts WHERE is_active = 1 ORDER BY id LIMIT 1"
                ).fetchone()
                if treasury_account is None:
                    QMessageBox.warning(
                        self, "لا توجد خزينة نشطة",
                        "لا يمكن تسجيل التحصيل قبل إنشاء خزينة نشطة من شاشة الخزينة.",
                    )
                    conn.rollback()
                    return

                paid_so_far = conn.execute(
                    "SELECT COALESCE(SUM(amount), 0) AS s FROM payments WHERE invoice_id = ?",
                    (invoice_id,),
                ).fetchone()["s"]

                remaining = max(0.0, float(inv["total_amount"]) - float(paid_so_far))
                if amount > remaining + 0.005:
                    QMessageBox.warning(
                        self,
                        "تجاوز المتبقي",
                        f"المبلغ أكبر من المتبقي على الفاتورة ({remaining:.2f} {CURRENCY}).",
                    )
                    return

                payment_cursor = conn.execute("""
                    INSERT INTO payments (
                        invoice_id, patient_id, payment_date,
                        amount, payment_method, reference_number
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (invoice_id, patient_id, pay_date, amount, method, ref))
                payment_id = payment_cursor.lastrowid

                # Patient collection and its treasury entry are one atomic operation.
                conn.execute("""
                    INSERT INTO treasury_transactions (
                        account_id, tx_date, tx_type, category, amount,
                        reference_number, source_module, source_id, description
                    )
                    VALUES (?, ?, 'إيراد', 'تحصيل مرضى', ?, ?, 'payments', ?, ?)
                """, (
                    treasury_account["id"], pay_date, amount, ref or inv["invoice_number"],
                    payment_id, f"تحصيل فاتورة {inv['invoice_number']} ({method})",
                ))

                new_paid = float(paid_so_far) + amount
                new_status = (
                    "مدفوعة بالكامل"
                    if new_paid >= float(inv["total_amount"]) - 0.005
                    else "مدفوعة جزئياً"
                )
                conn.execute("""
                    UPDATE invoices
                    SET status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (new_status, invoice_id))

                conn.execute("""
                    INSERT INTO audit_log (action, module, record_id, details)
                    VALUES ('PAYMENT', 'finance_payments', ?, ?)
                """, (invoice_id, f"دفعة {amount:.2f} على {inv['invoice_number']}"))
                conn.commit()

            self.payment_amount.setValue(0.01)
            self.payment_ref.clear()
            self.load_invoices_and_payments()
            self.build_statement()
            QMessageBox.information(
                self, "تم التسجيل",
                "تم تسجيل الدفعة وترحيلها إلى الخزينة بنجاح."
            )
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر تسجيل الدفعة:\n{exc}")

    def build_statement(self):
        patient_id = self.patient_combo.currentData()
        if patient_id is None:
            self.statement_text.clear()
            return

        with get_connection() as conn:
            patient = conn.execute(
                "SELECT full_name, patient_code FROM patients WHERE id = ?",
                (patient_id,),
            ).fetchone()
            invoices = conn.execute("""
                SELECT invoice_number, invoice_date, total_amount, status
                FROM invoices WHERE patient_id = ? ORDER BY invoice_date, id
            """, (patient_id,)).fetchall()
            payments = conn.execute("""
                SELECT p.payment_date, i.invoice_number, p.amount, p.payment_method
                FROM payments p
                INNER JOIN invoices i ON i.id = p.invoice_id
                WHERE p.patient_id = ? ORDER BY p.payment_date, p.id
            """, (patient_id,)).fetchall()

        total_inv = sum(float(i["total_amount"] or 0) for i in invoices)
        total_pay = sum(float(p["amount"] or 0) for p in payments)
        balance = max(0.0, total_inv - total_pay)

        lines = [
            f"كشف حساب المريض: {patient['full_name']} ({patient['patient_code']})",
            "=" * 55,
            "",
            "الفواتير:",
        ]
        for i in invoices:
            lines.append(
                f"  - {i['invoice_number']} | {i['invoice_date']} | "
                f"{float(i['total_amount']):.2f} {CURRENCY} | {i['status']}"
            )

        lines.extend(["", "المدفوعات:"])
        for p in payments:
            lines.append(
                f"  - {p['payment_date']} | {p['invoice_number']} | "
                f"{float(p['amount']):.2f} {CURRENCY} | {p['payment_method']}"
            )

        lines.extend([
            "",
            "=" * 55,
            f"إجمالي الفواتير: {total_inv:.2f} {CURRENCY}",
            f"إجمالي المدفوع:   {total_pay:.2f} {CURRENCY}",
            f"الرصيد المتبقي:  {balance:.2f} {CURRENCY}",
        ])
        self.statement_text.setPlainText("\n".join(lines))
