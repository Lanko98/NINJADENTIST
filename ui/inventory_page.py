"""Ninja Dentist - Inventory Management Module."""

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

TX_TYPES = ["توريد", "صرف", "تسوية"]
ITEM_CATEGORIES = [
    "عام",
    "مواد حشو",
    "تخدير ومستلزمات",
    "تعقيم ووقاية",
    "أدوات جراحية",
    "تعويضات ومعامل",
]


class InventoryPage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_item_id = None
        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        title = QLabel("إدارة المخازن والمستلزمات الطبية")
        title.setStyleSheet("font-size: 22px; font-weight: bold; padding: 4px;")
        root.addWidget(title)

        subtitle = QLabel(
            "متابعة الأصناف الطبية، حدود إعادة الطلب، حركات التوريد والصرف، والترحيل الاختياري للخزينة"
        )
        subtitle.setStyleSheet("color: #777;")
        root.addWidget(subtitle)

        kpi = QGridLayout()
        self.kpi_items = self._kpi_card("إجمالي الأصناف النشطة", "0")
        self.kpi_low = self._kpi_card("أصناف تحت حد الطلب", "0")
        self.kpi_value = self._kpi_card("قيمة المخزون التقريبية", f"0.00 {CURRENCY}")
        self.kpi_today_tx = self._kpi_card("حركات اليوم", "0")
        kpi.addWidget(self.kpi_items, 0, 0)
        kpi.addWidget(self.kpi_low, 0, 1)
        kpi.addWidget(self.kpi_value, 0, 2)
        kpi.addWidget(self.kpi_today_tx, 0, 3)
        root.addLayout(kpi)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)

        self._build_items_tab()
        self._build_transactions_tab()

    def _kpi_card(self, label, val):
        box = QGroupBox(label)
        lay = QVBoxLayout(box)
        lbl = QLabel(val)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size: 16px; font-weight: bold; padding: 6px;")
        lay.addWidget(lbl)
        box._val = lbl
        return box

    def _build_items_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        form_box = QGroupBox("بيانات الصنف")
        form = QFormLayout(form_box)

        self.item_code = QLineEdit()
        self.item_code.setPlaceholderText("مثال: INV-001")
        self.item_name = QLineEdit()
        self.item_name.setPlaceholderText("اسم الصنف أو المادة")
        self.item_category = QComboBox()
        self.item_category.setEditable(True)
        self.item_category.addItems(ITEM_CATEGORIES)
        self.item_unit = QLineEdit("قطعة")
        self.item_reorder = QDoubleSpinBox()
        self.item_reorder.setRange(0, 1_000_000)
        self.item_reorder.setValue(5)
        self.item_cost = QDoubleSpinBox()
        self.item_cost.setRange(0, 10_000_000)
        self.item_cost.setDecimals(2)
        self.item_supplier = QLineEdit()
        self.item_expiry = QDateEdit()
        self.item_expiry.setCalendarPopup(True)
        self.item_expiry.setDisplayFormat("yyyy-MM-dd")
        self.item_expiry.setDate(QDate.currentDate().addYears(1))
        self.item_notes = QLineEdit()

        form.addRow("كود الصنف:", self.item_code)
        form.addRow("اسم الصنف:", self.item_name)
        form.addRow("التصنيف:", self.item_category)
        form.addRow("وحدة القياس:", self.item_unit)
        form.addRow("حد إعادة الطلب:", self.item_reorder)
        form.addRow("تكلفة الوحدة:", self.item_cost)
        form.addRow("المورد:", self.item_supplier)
        form.addRow("تاريخ الصلاحية:", self.item_expiry)
        form.addRow("ملاحظات:", self.item_notes)

        btns = QHBoxLayout()
        save_btn = QPushButton("حفظ الصنف")
        save_btn.clicked.connect(self.save_item)
        clear_btn = QPushButton("صنف جديد")
        clear_btn.clicked.connect(self.clear_item_form)
        disable_btn = QPushButton("أرشفة الصنف")
        disable_btn.clicked.connect(self.archive_item)
        btns.addWidget(save_btn)
        btns.addWidget(clear_btn)
        btns.addWidget(disable_btn)
        btns.addStretch()
        form.addRow(btns)
        lay.addWidget(form_box)

        filter_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("بحث بالكود أو الاسم أو المورد...")
        self.search_input.textChanged.connect(self._load_items)
        self.low_only_check = QCheckBox("عرض الأصناف تحت حد الطلب فقط")
        self.low_only_check.stateChanged.connect(self._load_items)
        filter_row.addWidget(self.search_input, 3)
        filter_row.addWidget(self.low_only_check)
        lay.addLayout(filter_row)

        self.items_table = QTableWidget(0, 9)
        self.items_table.setHorizontalHeaderLabels([
            "الكود",
            "الصنف",
            "التصنيف",
            "الوحدة",
            "الرصيد الحالي",
            "حد الطلب",
            "تكلفة الوحدة",
            "الصلاحية",
            "الحالة",
        ])
        self.items_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.items_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.items_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.items_table.cellClicked.connect(self.on_item_clicked)
        lay.addWidget(self.items_table, 1)

        self.tabs.addTab(tab, "الأصناف والأرصدة")

    def _build_transactions_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        form_box = QGroupBox("تسجيل حركة مخزنية")
        form = QFormLayout(form_box)

        self.tx_item = QComboBox()
        self.tx_type = QComboBox()
        self.tx_type.addItems(TX_TYPES)
        self.tx_date = QDateEdit()
        self.tx_date.setCalendarPopup(True)
        self.tx_date.setDisplayFormat("yyyy-MM-dd")
        self.tx_date.setDate(QDate.currentDate())
        self.tx_qty = QDoubleSpinBox()
        self.tx_qty.setRange(0.01, 1_000_000)
        self.tx_qty.setDecimals(2)
        self.tx_qty.setValue(1)
        self.tx_unit_cost = QDoubleSpinBox()
        self.tx_unit_cost.setRange(0, 10_000_000)
        self.tx_unit_cost.setDecimals(2)
        self.tx_ref = QLineEdit()
        self.tx_notes = QTextEdit()
        self.tx_notes.setMaximumHeight(65)

        self.tx_post_treasury = QCheckBox(
            "ترحيل قيمة التوريد كمصروف في الخزينة الرئيسية (اختياري)"
        )
        self.tx_account = QComboBox()

        form.addRow("الصنف:", self.tx_item)
        form.addRow("نوع الحركة:", self.tx_type)
        form.addRow("التاريخ:", self.tx_date)
        form.addRow("الكمية / الرصيد الجديد للتسوية:", self.tx_qty)
        form.addRow("تكلفة الوحدة:", self.tx_unit_cost)
        form.addRow("رقم مرجعي:", self.tx_ref)
        form.addRow("الخزينة:", self.tx_account)
        form.addRow("", self.tx_post_treasury)
        form.addRow("ملاحظات:", self.tx_notes)

        save_tx = QPushButton("تنفيذ الحركة المخزنية")
        save_tx.clicked.connect(self.record_transaction)
        form.addRow(save_tx)
        lay.addWidget(form_box)

        self.tx_table = QTableWidget(0, 7)
        self.tx_table.setHorizontalHeaderLabels([
            "التاريخ",
            "الكود",
            "الصنف",
            "النوع",
            "الكمية",
            "الإجمالي",
            "المرجع",
        ])
        self.tx_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.tx_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        lay.addWidget(self.tx_table, 1)

        self.tabs.addTab(tab, "حركات المخزون")

    def refresh_all(self):
        self._load_combos()
        self._load_items()
        self._load_transactions()
        self._update_kpis()

    def _load_combos(self):
        current_item_id = self.tx_item.currentData()
        self.tx_item.clear()
        self.tx_account.clear()

        with get_connection() as conn:
            items = conn.execute(
                """
                SELECT id, item_code, name, unit, current_stock, unit_cost
                FROM inventory_items
                WHERE is_active = 1
                ORDER BY name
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

        for it in items:
            lbl = (
                f"{it['name']} ({it['item_code']}) - "
                f"رصيد: {float(it['current_stock'] or 0):.2f} {it['unit']}"
            )
            self.tx_item.addItem(lbl, it["id"])

        if current_item_id is not None:
            idx = self.tx_item.findData(current_item_id)
            if idx >= 0:
                self.tx_item.setCurrentIndex(idx)

        for acc in accounts:
            self.tx_account.addItem(acc["name"], acc["id"])

    def clear_item_form(self):
        self.selected_item_id = None
        self.item_code.clear()
        self.item_name.clear()
        self.item_category.setCurrentIndex(0)
        self.item_unit.setText("قطعة")
        self.item_reorder.setValue(5)
        self.item_cost.setValue(0)
        self.item_supplier.clear()
        self.item_expiry.setDate(QDate.currentDate().addYears(1))
        self.item_notes.clear()

    def save_item(self):
        code = self.item_code.text().strip()
        name = self.item_name.text().strip()
        if not code or not name:
            QMessageBox.warning(self, "تنبيه", "أدخل كود الصنف واسمه.")
            return

        category = self.item_category.currentText().strip() or "عام"
        unit = self.item_unit.text().strip() or "قطعة"
        reorder = float(self.item_reorder.value())
        cost = float(self.item_cost.value())
        supplier = self.item_supplier.text().strip()
        expiry = self.item_expiry.date().toString("yyyy-MM-dd")
        notes = self.item_notes.text().strip()

        try:
            with get_connection() as conn:
                if self.selected_item_id is not None:
                    conn.execute(
                        """
                        UPDATE inventory_items
                        SET item_code=?, name=?, category=?, unit=?,
                            reorder_level=?, unit_cost=?, expiry_date=?,
                            supplier_name=?, notes=?, updated_at=CURRENT_TIMESTAMP
                        WHERE id=?
                        """,
                        (
                            code, name, category, unit, reorder, cost,
                            expiry, supplier, notes, self.selected_item_id,
                        ),
                    )
                    msg = "تم تحديث بيانات الصنف."
                else:
                    conn.execute(
                        """
                        INSERT INTO inventory_items (
                            item_code, name, category, unit, current_stock,
                            reorder_level, unit_cost, expiry_date, supplier_name, notes
                        )
                        VALUES (?, ?, ?, ?, 0, ?, ?, ?, ?, ?)
                        """,
                        (
                            code, name, category, unit, reorder,
                            cost, expiry, supplier, notes,
                        ),
                    )
                    msg = "تم إضافة الصنف بنجاح."
                conn.commit()

            self.clear_item_form()
            self.refresh_all()
            QMessageBox.information(self, "تم", msg)
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر حفظ الصنف:\n{exc}")

    def archive_item(self):
        if self.selected_item_id is None:
            QMessageBox.warning(self, "تنبيه", "اختر صنفًا من الجدول أولًا.")
            return
        try:
            with get_connection() as conn:
                conn.execute(
                    """
                    UPDATE inventory_items
                    SET is_active = 0, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (self.selected_item_id,),
                )
                conn.commit()
            self.clear_item_form()
            self.refresh_all()
            QMessageBox.information(self, "تم", "تمت أرشفة الصنف.")
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر أرشفة الصنف:\n{exc}")

    def on_item_clicked(self, row, _col):
        code_item = self.items_table.item(row, 0)
        if not code_item:
            return
        item_id = code_item.data(Qt.ItemDataRole.UserRole)
        with get_connection() as conn:
            r = conn.execute(
                "SELECT * FROM inventory_items WHERE id = ?", (item_id,)
            ).fetchone()
        if not r:
            return
        self.selected_item_id = r["id"]
        self.item_code.setText(r["item_code"] or "")
        self.item_name.setText(r["name"] or "")
        self.item_category.setCurrentText(r["category"] or "عام")
        self.item_unit.setText(r["unit"] or "قطعة")
        self.item_reorder.setValue(float(r["reorder_level"] or 0))
        self.item_cost.setValue(float(r["unit_cost"] or 0))
        self.item_supplier.setText(r["supplier_name"] or "")
        if r["expiry_date"]:
            d = QDate.fromString(r["expiry_date"], "yyyy-MM-dd")
            if d.isValid():
                self.item_expiry.setDate(d)
        self.item_notes.setText(r["notes"] or "")

    def _load_items(self):
        search = f"%{self.search_input.text().strip()}%"
        low_only = self.low_only_check.isChecked()
        sql = """
            SELECT *
            FROM inventory_items
            WHERE is_active = 1
              AND (item_code LIKE ? OR name LIKE ? OR COALESCE(supplier_name, '') LIKE ?)
        """
        params = [search, search, search]
        if low_only:
            sql += " AND current_stock <= reorder_level"
        sql += " ORDER BY name"

        with get_connection() as conn:
            rows = conn.execute(sql, params).fetchall()

        self.items_table.setRowCount(0)
        for r in rows:
            row = self.items_table.rowCount()
            self.items_table.insertRow(row)
            stock = float(r["current_stock"] or 0)
            reorder = float(r["reorder_level"] or 0)
            status = "منخفض" if stock <= reorder else "متوفر"
            vals = [
                r["item_code"],
                r["name"],
                r["category"] or "",
                r["unit"] or "",
                f"{stock:.2f}",
                f"{reorder:.2f}",
                f"{float(r['unit_cost'] or 0):.2f}",
                r["expiry_date"] or "",
                status,
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, r["id"])
                if status == "منخفض" and col in (4, 8):
                    item.setBackground(Qt.GlobalColor.yellow)
                self.items_table.setItem(row, col, item)

    def record_transaction(self):
        item_id = self.tx_item.currentData()
        if item_id is None:
            QMessageBox.warning(self, "تنبيه", "أضف صنفًا نشطًا أولًا.")
            return

        tx_type = self.tx_type.currentText()
        tx_date = self.tx_date.date().toString("yyyy-MM-dd")
        qty = float(self.tx_qty.value())
        unit_cost = float(self.tx_unit_cost.value())
        ref = self.tx_ref.text().strip()
        notes = self.tx_notes.toPlainText().strip()

        if tx_type == "توريد" and self.tx_post_treasury.isChecked() and self.tx_account.currentData() is None:
            QMessageBox.warning(
                self, "لا توجد خزينة",
                "اختر خزينة نشطة أو ألغِ خيار الترحيل إلى الخزينة."
            )
            return

        try:
            with get_connection() as conn:
                row = conn.execute(
                    "SELECT id, name, current_stock, unit_cost FROM inventory_items WHERE id = ?",
                    (item_id,),
                ).fetchone()
                if not row:
                    return

                current_stock = float(row["current_stock"] or 0)
                effective_cost = unit_cost if unit_cost > 0 else float(row["unit_cost"] or 0)

                if tx_type == "توريد":
                    new_stock = current_stock + qty
                    delta_qty = qty
                elif tx_type == "صرف":
                    if current_stock < qty:
                        QMessageBox.warning(
                            self, "تنبيه", "الرصيد الحالي لا يكفي لإتمام الصرف."
                        )
                        return
                    new_stock = current_stock - qty
                    delta_qty = -qty
                else:  # تسوية (إدخال الرصيد الفعلي الجديد)
                    new_stock = qty
                    delta_qty = new_stock - current_stock

                total_cost = abs(delta_qty) * effective_cost

                cur = conn.execute(
                    """
                    INSERT INTO inventory_transactions (
                        item_id, tx_date, tx_type, quantity, unit_cost,
                        total_cost, reference_number, notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item_id, tx_date, tx_type, delta_qty,
                        effective_cost, total_cost, ref, notes,
                    ),
                )
                tx_id = cur.lastrowid

                conn.execute(
                    """
                    UPDATE inventory_items
                    SET current_stock = ?, unit_cost = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (new_stock, effective_cost, item_id),
                )

                if tx_type == "توريد" and self.tx_post_treasury.isChecked():
                    acc_id = self.tx_account.currentData()
                    if acc_id and total_cost > 0:
                        conn.execute(
                            """
                            INSERT INTO treasury_transactions (
                                account_id, tx_date, tx_type, category, amount,
                                reference_number, source_module, source_id, description
                            )
                            VALUES (?, ?, 'مصروف', 'مشتريات مخازن', ?, ?, 'inventory', ?, ?)
                            """,
                            (
                                acc_id,
                                tx_date,
                                -total_cost,
                                ref,
                                tx_id,
                                f"توريد مخزون: {row['name']} ({qty:.2f})",
                            ),
                        )

                conn.commit()

            self.tx_ref.clear()
            self.tx_notes.clear()
            self.tx_post_treasury.setChecked(False)
            self.refresh_all()
            QMessageBox.information(self, "تم", "تم تسجيل الحركة وتحديث الرصيد.")
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر تسجيل الحركة:\n{exc}")

    def _load_transactions(self):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT t.tx_date, i.item_code, i.name, t.tx_type,
                       t.quantity, t.total_cost, t.reference_number
                FROM inventory_transactions t
                INNER JOIN inventory_items i ON i.id = t.item_id
                ORDER BY t.id DESC
                LIMIT 200
                """
            ).fetchall()

        self.tx_table.setRowCount(0)
        for r in rows:
            row = self.tx_table.rowCount()
            self.tx_table.insertRow(row)
            vals = [
                r["tx_date"],
                r["item_code"],
                r["name"],
                r["tx_type"],
                f"{float(r['quantity'] or 0):.2f}",
                f"{float(r['total_cost'] or 0):.2f}",
                r["reference_number"] or "",
            ]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tx_table.setItem(row, col, item)

    def _update_kpis(self):
        today = QDate.currentDate().toString("yyyy-MM-dd")
        with get_connection() as conn:
            total_items = conn.execute(
                "SELECT COUNT(*) AS c FROM inventory_items WHERE is_active = 1"
            ).fetchone()["c"]
            low_items = conn.execute(
                """
                SELECT COUNT(*) AS c
                FROM inventory_items
                WHERE is_active = 1 AND current_stock <= reorder_level
                """
            ).fetchone()["c"]
            stock_val = conn.execute(
                """
                SELECT COALESCE(SUM(current_stock * unit_cost), 0) AS s
                FROM inventory_items
                WHERE is_active = 1
                """
            ).fetchone()["s"]
            today_tx = conn.execute(
                "SELECT COUNT(*) AS c FROM inventory_transactions WHERE tx_date = ?",
                (today,),
            ).fetchone()["c"]

        self.kpi_items._val.setText(str(total_items))
        self.kpi_low._val.setText(str(low_items))
        self.kpi_value._val.setText(f"{float(stock_val or 0):.2f} {CURRENCY}")
        self.kpi_today_tx._val.setText(str(today_tx))
