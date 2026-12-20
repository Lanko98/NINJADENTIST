import sqlite3
from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
)

from database import db as db_module


class LaboratoryPage(QWidget):
    """إدارة طلبات المعامل والتركيبات السنية."""

    STATUSES = [
        "قيد التجهيز",
        "تم الإرسال للمعمل",
        "بانتظار البروفة",
        "تم الاستلام",
        "متأخر",
    ]

    WORK_TYPES = [
        "تاج زيركون (Zirconia Crown)",
        "فينير (E-max Veneer)",
        "جسر ثابت (Bridge)",
        "تركيبة متحركة (Denture)",
        "زراعة / دعامة (Implant / Abutment)",
        "جهاز تقويم (Retainer / Aligner)",
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self._init_storage()
        self._build_ui()
        self.refresh_all()

    def _get_db_path(self) -> Path:
        if hasattr(db_module, "get_data_directory"):
            base = Path(db_module.get_data_directory())
        else:
            base = Path.home() / "NinjaDentist"
        base.mkdir(parents=True, exist_ok=True)
        return base / "ninja_dentist.db"

    def _connect(self) -> sqlite3.Connection:
        if hasattr(db_module, "get_connection"):
            conn = db_module.get_connection()
            if getattr(conn, "row_factory", None) is None:
                conn.row_factory = sqlite3.Row
            return conn
        conn = sqlite3.connect(str(self._get_db_path()), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 30000;")
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_storage(self):
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS lab_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patient_name TEXT NOT NULL,
                    lab_name TEXT NOT NULL,
                    work_type TEXT NOT NULL,
                    tooth_numbers TEXT DEFAULT '',
                    shade TEXT DEFAULT '',
                    cost REAL DEFAULT 0.0,
                    sent_date TEXT,
                    due_date TEXT,
                    status TEXT DEFAULT 'قيد التجهيز',
                    notes TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        # بطاقات ملخص سريعة
        stats_grid = QGridLayout()
        stats_grid.setSpacing(14)

        self.lbl_total_orders = self._create_stat_card("إجمالي الطلبات", "0", stats_grid, 0, 0)
        self.lbl_in_lab = self._create_stat_card("في المعمل حالياً", "0", stats_grid, 0, 1)
        self.lbl_ready = self._create_stat_card("تم الاستلام", "0", stats_grid, 0, 2)
        self.lbl_total_cost = self._create_stat_card("إجمالي تكلفة المعامل", "0.00", stats_grid, 0, 3)
        layout.addLayout(stats_grid)

        # نموذج إضافة / تحديث طلب معمل
        form_card = QFrame()
        form_card.setObjectName("ContentCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(18, 18, 18, 18)
        form_layout.setSpacing(12)

        title = QLabel("تسجيل / تحديث طلب معمل")
        title.setObjectName("SectionTitle")
        form_layout.addWidget(title)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)

        self.patient_combo = QComboBox()
        self.patient_combo.setEditable(True)
        self.patient_combo.setPlaceholderText("اسم المريض")

        self.lab_input = QLineEdit()
        self.lab_input.setPlaceholderText("اسم المعمل (مثال: معمل الابتسامة)")

        self.work_type_combo = QComboBox()
        self.work_type_combo.addItems(self.WORK_TYPES)

        self.teeth_input = QLineEdit()
        self.teeth_input.setPlaceholderText("أرقام الأسنان (مثال: 11, 12, 21)")

        self.shade_input = QLineEdit()
        self.shade_input.setPlaceholderText("درجة اللون (مثال: A2)")

        self.cost_input = QDoubleSpinBox()
        self.cost_input.setRange(0, 1_000_000)
        self.cost_input.setDecimals(2)

        self.sent_date = QDateEdit()
        self.sent_date.setCalendarPopup(True)
        self.sent_date.setDate(QDate.currentDate())

        self.due_date = QDateEdit()
        self.due_date.setCalendarPopup(True)
        self.due_date.setDate(QDate.currentDate().addDays(5))

        self.status_combo = QComboBox()
        self.status_combo.addItems(self.STATUSES)

        self.notes_input = QTextEdit()
        self.notes_input.setFixedHeight(65)
        self.notes_input.setPlaceholderText("ملاحظات فنية أو تعليمات للمعمل...")

        grid.addWidget(QLabel("المريض:"), 0, 0)
        grid.addWidget(self.patient_combo, 0, 1)
        grid.addWidget(QLabel("اسم المعمل:"), 0, 2)
        grid.addWidget(self.lab_input, 0, 3)

        grid.addWidget(QLabel("نوع التركيبة:"), 1, 0)
        grid.addWidget(self.work_type_combo, 1, 1)
        grid.addWidget(QLabel("أرقام الأسنان:"), 1, 2)
        grid.addWidget(self.teeth_input, 1, 3)

        grid.addWidget(QLabel("اللون (Shade):"), 2, 0)
        grid.addWidget(self.shade_input, 2, 1)
        grid.addWidget(QLabel("التكلفة:"), 2, 2)
        grid.addWidget(self.cost_input, 2, 3)

        grid.addWidget(QLabel("تاريخ الإرسال:"), 3, 0)
        grid.addWidget(self.sent_date, 3, 1)
        grid.addWidget(QLabel("تاريخ التسليم المتوقع:"), 3, 2)
        grid.addWidget(self.due_date, 3, 3)

        grid.addWidget(QLabel("الحالة:"), 4, 0)
        grid.addWidget(self.status_combo, 4, 1)

        form_layout.addLayout(grid)
        form_layout.addWidget(QLabel("ملاحظات:"))
        form_layout.addWidget(self.notes_input)

        btns = QHBoxLayout()
        self.btn_save = QPushButton("حفظ الطلب")
        self.btn_update = QPushButton("تحديث المحدد")
        self.btn_delete = QPushButton("حذف المحدد")
        self.btn_clear = QPushButton("تفريغ الحقول")

        self.btn_save.clicked.connect(self.save_order)
        self.btn_update.clicked.connect(self.update_order)
        self.btn_delete.clicked.connect(self.delete_order)
        self.btn_clear.clicked.connect(self.clear_form)

        for b in (self.btn_save, self.btn_update, self.btn_delete, self.btn_clear):
            btns.addWidget(b)
        btns.addStretch()
        form_layout.addLayout(btns)
        layout.addWidget(form_card)

        # شريط البحث والفلترة
        filter_bar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("بحث باسم المريض أو المعمل أو رقم السن...")
        self.search_input.textChanged.connect(self.load_orders)

        self.filter_status = QComboBox()
        self.filter_status.addItem("كل الحالات")
        self.filter_status.addItems(self.STATUSES)
        self.filter_status.currentIndexChanged.connect(self.load_orders)

        filter_bar.addWidget(self.search_input, 2)
        filter_bar.addWidget(self.filter_status, 1)
        layout.addLayout(filter_bar)

        # جدول الطلبات
        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels([
            "ID", "المريض", "المعمل", "التركيبة", "الأسنان",
            "اللون", "التكلفة", "الإرسال", "الاستحقاق", "الحالة"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._on_row_selected)
        layout.addWidget(self.table, 1)

        self.selected_id = None

    def _create_stat_card(self, title: str, value: str, grid: QGridLayout, row: int, col: int) -> QLabel:
        card = QFrame()
        card.setObjectName("StatCard")
        v = QVBoxLayout(card)
        v.setContentsMargins(16, 14, 16, 14)
        lbl_t = QLabel(title)
        lbl_t.setObjectName("StatTitle")
        lbl_v = QLabel(value)
        lbl_v.setObjectName("StatValue")
        v.addWidget(lbl_t)
        v.addWidget(lbl_v)
        grid.addWidget(card, row, col)
        return lbl_v

    def _load_patients(self):
        current = self.patient_combo.currentText()
        names = []
        try:
            with self._connect() as conn:
                tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
                if "patients" in tables:
                    cols = [c[1] for c in conn.execute("PRAGMA table_info(patients)")]
                    name_col = "full_name" if "full_name" in cols else ("name" if "name" in cols else None)
                    if name_col:
                        rows = conn.execute(f"SELECT DISTINCT {name_col} FROM patients WHERE {name_col} IS NOT NULL ORDER BY {name_col}").fetchall()
                        names = [r[0] for r in rows if r[0]]
        except Exception:
            pass
        self.patient_combo.clear()
        self.patient_combo.addItems(names)
        if current:
            self.patient_combo.setCurrentText(current)

    def _collect_payload(self):
        patient_name = self.patient_combo.currentText().strip()
        lab_name = self.lab_input.text().strip()
        if not patient_name or not lab_name:
            QMessageBox.warning(self, "تنبيه", "يرجى إدخال اسم المريض واسم المعمل.")
            return None
        return (
            patient_name,
            lab_name,
            self.work_type_combo.currentText(),
            self.teeth_input.text().strip(),
            self.shade_input.text().strip(),
            float(self.cost_input.value()),
            self.sent_date.date().toString("yyyy-MM-dd"),
            self.due_date.date().toString("yyyy-MM-dd"),
            self.status_combo.currentText(),
            self.notes_input.toPlainText().strip(),
        )

    def save_order(self):
        payload = self._collect_payload()
        if not payload:
            return
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO lab_orders
                (patient_name, lab_name, work_type, tooth_numbers, shade, cost, sent_date, due_date, status, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                payload,
            )
            conn.commit()
        self.clear_form()
        self.refresh_all()
        QMessageBox.information(self, "تم", "تم حفظ طلب المعمل بنجاح.")

    def update_order(self):
        if not self.selected_id:
            QMessageBox.information(self, "تنبيه", "اختر طلباً من الجدول أولاً.")
            return
        payload = self._collect_payload()
        if not payload:
            return
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE lab_orders
                SET patient_name=?, lab_name=?, work_type=?, tooth_numbers=?, shade=?,
                    cost=?, sent_date=?, due_date=?, status=?, notes=?
                WHERE id=?
                """,
                (*payload, self.selected_id),
            )
            conn.commit()
        self.refresh_all()
        QMessageBox.information(self, "تم", "تم تحديث طلب المعمل.")

    def delete_order(self):
        if not self.selected_id:
            QMessageBox.information(self, "تنبيه", "اختر طلباً من الجدول أولاً.")
            return
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل تريد حذف طلب المعمل المحدد؟")
        if reply != QMessageBox.Yes:
            return
        with self._connect() as conn:
            conn.execute("DELETE FROM lab_orders WHERE id=?", (self.selected_id,))
            conn.commit()
        self.clear_form()
        self.refresh_all()

    def clear_form(self):
        self.selected_id = None
        self.patient_combo.setCurrentText("")
        self.lab_input.clear()
        self.teeth_input.clear()
        self.shade_input.clear()
        self.cost_input.setValue(0.0)
        self.sent_date.setDate(QDate.currentDate())
        self.due_date.setDate(QDate.currentDate().addDays(5))
        self.status_combo.setCurrentIndex(0)
        self.notes_input.clear()
        self.table.clearSelection()

    def _on_row_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        row = rows[0].row()
        order_id = int(self.table.item(row, 0).text())
        with self._connect() as conn:
            rec = conn.execute("SELECT * FROM lab_orders WHERE id=?", (order_id,)).fetchone()
        if not rec:
            return
        self.selected_id = rec["id"]
        self.patient_combo.setCurrentText(rec["patient_name"] or "")
        self.lab_input.setText(rec["lab_name"] or "")
        idx = self.work_type_combo.findText(rec["work_type"] or "")
        if idx >= 0:
            self.work_type_combo.setCurrentIndex(idx)
        self.teeth_input.setText(rec["tooth_numbers"] or "")
        self.shade_input.setText(rec["shade"] or "")
        self.cost_input.setValue(float(rec["cost"] or 0.0))
        if rec["sent_date"]:
            self.sent_date.setDate(QDate.fromString(rec["sent_date"], "yyyy-MM-dd"))
        if rec["due_date"]:
            self.due_date.setDate(QDate.fromString(rec["due_date"], "yyyy-MM-dd"))
        s_idx = self.status_combo.findText(rec["status"] or "")
        if s_idx >= 0:
            self.status_combo.setCurrentIndex(s_idx)
        self.notes_input.setPlainText(rec["notes"] or "")

    def load_orders(self):
        q = f"%{self.search_input.text().strip()}%"
        status_filter = self.filter_status.currentText()
        sql = """
            SELECT * FROM lab_orders
            WHERE (patient_name LIKE ? OR lab_name LIKE ? OR tooth_numbers LIKE ?)
        """
        params = [q, q, q]
        if status_filter != "كل الحالات":
            sql += " AND status = ?"
            params.append(status_filter)
        sql += " ORDER BY id DESC"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            all_rows = conn.execute("SELECT status, cost, due_date FROM lab_orders").fetchall()

        self.table.setRowCount(len(rows))
        for r_idx, rec in enumerate(rows):
            vals = [
                str(rec["id"]),
                rec["patient_name"] or "",
                rec["lab_name"] or "",
                rec["work_type"] or "",
                rec["tooth_numbers"] or "",
                rec["shade"] or "",
                f"{float(rec['cost'] or 0):.2f}",
                rec["sent_date"] or "",
                rec["due_date"] or "",
                rec["status"] or "",
            ]
            for c_idx, val in enumerate(vals):
                item = QTableWidgetItem(val)
                if c_idx == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r_idx, c_idx, item)

        today_str = date.today().isoformat()
        total_cnt = len(all_rows)
        in_lab_cnt = sum(1 for r in all_rows if r["status"] in ("قيد التجهيز", "تم الإرسال للمعمل", "بانتظار البروفة"))
        ready_cnt = sum(1 for r in all_rows if r["status"] == "تم الاستلام")
        total_cost = sum(float(r["cost"] or 0.0) for r in all_rows)
        overdue_cnt = sum(1 for r in all_rows if r["status"] != "تم الاستلام" and (r["due_date"] or "") < today_str)

        self.lbl_total_orders.setText(str(total_cnt))
        self.lbl_in_lab.setText(f"{in_lab_cnt} ({overdue_cnt} متأخر)")
        self.lbl_ready.setText(str(ready_cnt))
        self.lbl_total_cost.setText(f"{total_cost:.2f}")

    def refresh_all(self):
        self._load_patients()
        self.load_orders()
