"""Ninja Dentist - Treasury, Expenses & Revenues Module."""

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
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from config import CURRENCY
from database.db import get_connection

EXPENSE_CATEGORIES = [
    "مستلزمات طبية وأسنان",
    "معامل أسنان",
    "رواتب وأجور",
    "إيجار ومرافق",
    "صيانة وتعقيم",
    "تسويق وإعلانات",
    "مصروفات متنوعة",
]

REVENUE_CATEGORIES = [
    "إيراد إضافي",
    "استشارة خارجية",
    "تحصيل متأخرات",
    "إيرادات أخرى",
]


class TreasuryPage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(12)

        title = QLabel("الخزينة والمصروفات والإيرادات")
        title.setStyleSheet("font-size: 22px; font-weight: bold; padding: 4px;")
        main_layout.addWidget(title)

        subtitle = QLabel(
            "متابعة أرصدة الخزائن والحسابات، تسجيل الإيرادات والمصروفات، وحركة النقدية"
        )
        subtitle.setStyleSheet("color: #777;")
        main_layout.addWidget(subtitle)

        kpi_layout = QGridLayout()
        kpi_layout.setSpacing(10)

        self.cash_card = self._create_kpi_card("رصيد الخزينة الرئيسية", f"0.00 {CURRENCY}")
        self.rev_card = self._create_kpi_card("إجمالي الإيرادات", f"0.00 {CURRENCY}")
        self.exp_card = self._create_kpi_card("إجمالي المصروفات", f"0.00 {CURRENCY}")
        self.net_card = self._create_kpi_card("صافي الحركة", f"0.00 {CURRENCY}")

        kpi_layout.addWidget(self.cash_card, 0, 0)
        kpi_layout.addWidget(self.rev_card, 0, 1)
        kpi_layout.addWidget(self.exp_card, 0, 2)
        kpi_layout.addWidget(self.net_card, 0, 3)
        main_layout.addLayout(kpi_layout)

        form_group = QGroupBox("تسجيل حركة مالية (إيراد / مصروف / تحويل)")
        form = QFormLayout(form_group)

        self.account_combo = QComboBox()
        self.account_combo.setMinimumHeight(34)
        form.addRow("الخزينة / الحساب:", self.account_combo)

        self.tx_type_combo = QComboBox()
        self.tx_type_combo.addItems(["مصروف", "إيراد", "تحويل"])
        self.tx_type_combo.setMinimumHeight(34)
        self.tx_type_combo.currentTextChanged.connect(self.on_tx_type_changed)
        form.addRow("نوع الحركة:", self.tx_type_combo)

        self.target_account_combo = QComboBox()
        self.target_account_combo.setMinimumHeight(34)
        self.target_account_label = QLabel("إلى خزينة / حساب:")
        form.addRow(self.target_account_label, self.target_account_combo)

        self.category_combo = QComboBox()
        self.category_combo.setMinimumHeight(34)
        form.addRow("التصنيف:", self.category_combo)

        self.tx_date = QDateEdit()
        self.tx_date.setCalendarPopup(True)
        self.tx_date.setDisplayFormat("yyyy-MM-dd")
        self.tx_date.setDate(QDate.currentDate())
        form.addRow("التاريخ:", self.tx_date)

        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0.01, 10_000_000)
        self.amount_input.setDecimals(2)
        form.addRow("المبلغ:", self.amount_input)

        self.ref_input = QLineEdit()
        self.ref_input.setPlaceholderText("رقم إيصال / مرجع (اختياري)")
        form.addRow("المرجع:", self.ref_input)

        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText("بيان أو تفصيل الحركة...")
        form.addRow("البيان:", self.desc_input)

        btn_row = QHBoxLayout()
        self.save_btn = QPushButton("حفظ الحركة")
        self.save_btn.clicked.connect(self.save_transaction)

        self.sync_payments_btn = QPushButton("مزامنة مدفوعات المرضى للخزينة")
        self.sync_payments_btn.clicked.connect(self.sync_patient_payments)

        self.refresh_btn = QPushButton("تحديث")
        self.refresh_btn.clicked.connect(self.refresh_all)

        btn_row.addWidget(self.save_btn)
        btn_row.addWidget(self.sync_payments_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.refresh_btn)
        form.addRow(btn_row)

        main_layout.addWidget(form_group)

        filter_row = QHBoxLayout()
        self.filter_type = QComboBox()
        self.filter_type.addItems(["الكل", "إيراد", "مصروف", "تحويل"])
        self.filter_type.currentTextChanged.connect(self.load_transactions)

        self.filter_date_from = QDateEdit()
        self.filter_date_from.setCalendarPopup(True)
        self.filter_date_from.setDisplayFormat("yyyy-MM-dd")
        self.filter_date_from.setDate(QDate.currentDate().addMonths(-1))
        self.filter_date_from.dateChanged.connect(self.load_transactions)

        self.filter_date_to = QDateEdit()
        self.filter_date_to.setCalendarPopup(True)
        self.filter_date_to.setDisplayFormat("yyyy-MM-dd")
        self.filter_date_to.setDate(QDate.currentDate())
        self.filter_date_to.dateChanged.connect(self.load_transactions)

        filter_row.addWidget(QLabel("النوع:"))
        filter_row.addWidget(self.filter_type)
        filter_row.addWidget(QLabel("من:"))
        filter_row.addWidget(self.filter_date_from)
        filter_row.addWidget(QLabel("إلى:"))
        filter_row.addWidget(self.filter_date_to)
        filter_row.addStretch()
        main_layout.addLayout(filter_row)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "التاريخ",
            "الخزينة / الحساب",
            "النوع",
            "التصنيف",
            "المبلغ",
            "المرجع",
            "البيان",
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        main_layout.addWidget(self.table, 1)

        self.on_tx_type_changed(self.tx_type_combo.currentText())

    def _create_kpi_card(self, label_text, value_text):
        box = QGroupBox(label_text)
        layout = QVBoxLayout(box)
        val = QLabel(value_text)
        val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        val.setStyleSheet("font-size: 16px; font-weight: bold; padding: 6px;")
        layout.addWidget(val)
        box._value_label = val
        return box

    def on_tx_type_changed(self, tx_type):
        self.category_combo.clear()
        is_transfer = tx_type == "تحويل"
        self.target_account_label.setVisible(is_transfer)
        self.target_account_combo.setVisible(is_transfer)

        if tx_type == "مصروف":
            self.category_combo.addItems(EXPENSE_CATEGORIES)
        elif tx_type == "إيراد":
            self.category_combo.addItems(REVENUE_CATEGORIES)
        else:
            self.category_combo.addItem("تحويل داخلي")

    def load_accounts(self):
        self.account_combo.clear()
        self.target_account_combo.clear()

        with get_connection() as conn:
            accounts = conn.execute("""
                SELECT id, name, account_type
                FROM treasury_accounts
                WHERE is_active = 1
                ORDER BY id
            """).fetchall()

        for acc in accounts:
            label = f"{acc['name']} ({acc['account_type']})"
            self.account_combo.addItem(label, acc["id"])
            self.target_account_combo.addItem(label, acc["id"])

    def save_transaction(self):
        acc_id = self.account_combo.currentData()
        if acc_id is None:
            QMessageBox.warning(self, "تنبيه", "اختر الخزينة أو الحساب.")
            return

        tx_type = self.tx_type_combo.currentText()
        category = self.category_combo.currentText()
        tx_date = self.tx_date.date().toString("yyyy-MM-dd")
        amount = self.amount_input.value()
        ref = self.ref_input.text().strip()
        desc = self.desc_input.text().strip()

        if tx_type == "تحويل":
            target_id = self.target_account_combo.currentData()
            if target_id is None or target_id == acc_id:
                QMessageBox.warning(self, "تنبيه", "اختر حساباً مستهدفاً مختلفاً للتحويل.")
                return

        try:
            with get_connection() as conn:
                if tx_type == "تحويل":
                    target_id = self.target_account_combo.currentData()
                    conn.execute("""
                        INSERT INTO treasury_transactions (
                            account_id, tx_date, tx_type, category, amount,
                            reference_number, source_module, description
                        )
                        VALUES (?, ?, 'تحويل', 'تحويل صادر', ?, ?, 'treasury', ?)
                    """, (acc_id, tx_date, -amount, ref, desc or "تحويل بين الخزائن"))

                    conn.execute("""
                        INSERT INTO treasury_transactions (
                            account_id, tx_date, tx_type, category, amount,
                            reference_number, source_module, description
                        )
                        VALUES (?, ?, 'تحويل', 'تحويل وارد', ?, ?, 'treasury', ?)
                    """, (target_id, tx_date, amount, ref, desc or "تحويل بين الخزائن"))
                else:
                    signed_amount = amount if tx_type == "إيراد" else -amount
                    conn.execute("""
                        INSERT INTO treasury_transactions (
                            account_id, tx_date, tx_type, category, amount,
                            reference_number, source_module, description
                        )
                        VALUES (?, ?, ?, ?, ?, ?, 'treasury', ?)
                    """, (acc_id, tx_date, tx_type, category, signed_amount, ref, desc))

                conn.execute("""
                    INSERT INTO audit_log (action, module, record_id, details)
                    VALUES ('CREATE', 'treasury', ?, ?)
                """, (acc_id, f"{tx_type}: {amount:.2f} ({category})"))
                conn.commit()

            self.amount_input.setValue(0.01)
            self.ref_input.clear()
            self.desc_input.clear()
            self.refresh_all()
            QMessageBox.information(self, "تم الحفظ", "تم تسجيل الحركة المالية بنجاح.")
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر حفظ الحركة:\n{exc}")

    def sync_patient_payments(self):
        try:
            with get_connection() as conn:
                main_acc = conn.execute(
                    "SELECT id FROM treasury_accounts ORDER BY id LIMIT 1"
                ).fetchone()
                if not main_acc:
                    return
                acc_id = main_acc["id"]

                payments = conn.execute("""
                    SELECT p.id, p.payment_date, p.amount, p.payment_method, i.invoice_number
                    FROM payments p
                    INNER JOIN invoices i ON i.id = p.invoice_id
                    WHERE NOT EXISTS (
                        SELECT 1 FROM treasury_transactions t
                        WHERE t.source_module = 'payments' AND t.source_id = p.id
                    )
                """).fetchall()

                added = 0
                for p in payments:
                    conn.execute("""
                        INSERT INTO treasury_transactions (
                            account_id, tx_date, tx_type, category, amount,
                            reference_number, source_module, source_id, description
                        )
                        VALUES (?, ?, 'إيراد', 'تحصيل مرضى', ?, ?, 'payments', ?, ?)
                    """, (
                        acc_id,
                        p["payment_date"],
                        float(p["amount"] or 0),
                        p["invoice_number"],
                        p["id"],
                        f"دفعة فاتورة {p['invoice_number']} ({p['payment_method']})",
                    ))
                    added += 1
                conn.commit()

            self.refresh_all()
            QMessageBox.information(
                self,
                "تمت المزامنة",
                f"تمت إضافة {added} حركة تحصيل جديدة إلى الخزينة.",
            )
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر مزامنة المدفوعات:\n{exc}")

    def refresh_all(self):
        self.load_accounts()
        self.load_transactions()
        self.update_kpis()

    def load_transactions(self):
        self.table.setRowCount(0)
        tx_filter = self.filter_type.currentText()
        d_from = self.filter_date_from.date().toString("yyyy-MM-dd")
        d_to = self.filter_date_to.date().toString("yyyy-MM-dd")

        query = """
            SELECT
                t.tx_date,
                a.name AS account_name,
                t.tx_type,
                t.category,
                t.amount,
                t.reference_number,
                t.description
            FROM treasury_transactions t
            INNER JOIN treasury_accounts a ON a.id = t.account_id
            WHERE t.tx_date BETWEEN ? AND ?
        """
        params = [d_from, d_to]

        if tx_filter != "الكل":
            query += " AND t.tx_type = ?"
            params.append(tx_filter)

        query += " ORDER BY t.tx_date DESC, t.id DESC"

        with get_connection() as conn:
            rows = conn.execute(query, params).fetchall()

        for r in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            vals = [
                r["tx_date"],
                r["account_name"],
                r["tx_type"],
                r["category"],
                f"{float(r['amount'] or 0):.2f}",
                r["reference_number"] or "",
                r["description"] or "",
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, col, item)

    def update_kpis(self):
        with get_connection() as conn:
            main_acc = conn.execute(
                "SELECT id, opening_balance FROM treasury_accounts ORDER BY id LIMIT 1"
            ).fetchone()
            main_bal = 0.0
            if main_acc:
                tx_sum = conn.execute(
                    "SELECT COALESCE(SUM(amount), 0) AS s FROM treasury_transactions WHERE account_id = ?",
                    (main_acc["id"],),
                ).fetchone()["s"]
                main_bal = float(main_acc["opening_balance"] or 0) + float(tx_sum or 0)

            rev = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) AS s FROM treasury_transactions WHERE amount > 0"
            ).fetchone()["s"]
            exp = conn.execute(
                "SELECT COALESCE(SUM(ABS(amount)), 0) AS s FROM treasury_transactions WHERE amount < 0 AND tx_type = 'مصروف'"
            ).fetchone()["s"]

            net = float(rev or 0) - float(exp or 0)

        self.cash_card._value_label.setText(f"{main_bal:.2f} {CURRENCY}")
        self.rev_card._value_label.setText(f"{float(rev or 0):.2f} {CURRENCY}")
        self.exp_card._value_label.setText(f"{float(exp or 0):.2f} {CURRENCY}")
        self.net_card._value_label.setText(f"{net:.2f} {CURRENCY}")
