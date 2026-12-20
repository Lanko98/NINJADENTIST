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
    QTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
)

from database import db as db_module


class CrmPage(QWidget):
    """إدارة متابعة المرضى (CRM) والتذكيرات بعد الجلسات."""

    CHANNELS = ["واتساب", "مكالمة هاتفية", "SMS", "بريد إلكتروني", "زيارة بالعيادة"]
    STATUSES = ["مجدولة", "تم التواصل", "لم يرد", "تم حجز موعد", "ملغاة"]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.selected_id = None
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
                CREATE TABLE IF NOT EXISTS crm_followups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patient_name TEXT NOT NULL,
                    phone TEXT DEFAULT '',
                    channel TEXT DEFAULT 'واتساب',
                    follow_up_date TEXT,
                    status TEXT DEFAULT 'مجدولة',
                    topic TEXT DEFAULT '',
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

        stats_grid = QGridLayout()
        stats_grid.setSpacing(14)
        self.lbl_total = self._create_stat_card("إجمالي المتابعات", "0", stats_grid, 0, 0)
        self.lbl_due_today = self._create_stat_card("متابعات اليوم", "0", stats_grid, 0, 1)
        self.lbl_booked = self._create_stat_card("تم حجز موعد", "0", stats_grid, 0, 2)
        self.lbl_no_reply = self._create_stat_card("لم يرد / بانتظار", "0", stats_grid, 0, 3)
        layout.addLayout(stats_grid)

        form_card = QFrame()
        form_card.setObjectName("ContentCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(18, 18, 18, 18)
        form_layout.setSpacing(12)

        heading = QLabel("إضافة / تحديث متابعة مريض")
        heading.setObjectName("SectionTitle")
        form_layout.addWidget(heading)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)

        self.patient_combo = QComboBox()
        self.patient_combo.setEditable(True)
        self.patient_combo.setPlaceholderText("اسم المريض")

        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("رقم الهاتف / واتساب")

        self.channel_combo = QComboBox()
        self.channel_combo.addItems(self.CHANNELS)

        self.followup_date = QDateEdit()
        self.followup_date.setCalendarPopup(True)
        self.followup_date.setDate(QDate.currentDate())

        self.status_combo = QComboBox()
        self.status_combo.addItems(self.STATUSES)

        self.topic_input = QLineEdit()
        self.topic_input.setPlaceholderText("سبب المتابعة (مثال: متابعة بعد حشو عصب، تذكير كشف دوري)")

        self.notes_input = QTextEdit()
        self.notes_input.setFixedHeight(60)
        self.notes_input.setPlaceholderText("ملخص المكالمة أو الرد...")

        grid.addWidget(QLabel("المريض:"), 0, 0)
        grid.addWidget(self.patient_combo, 0, 1)
        grid.addWidget(QLabel("الهاتف:"), 0, 2)
        grid.addWidget(self.phone_input, 0, 3)

        grid.addWidget(QLabel("قناة التواصل:"), 1, 0)
        grid.addWidget(self.channel_combo, 1, 1)
        grid.addWidget(QLabel("تاريخ المتابعة:"), 1, 2)
        grid.addWidget(self.followup_date, 1, 3)

        grid.addWidget(QLabel("الحالة:"), 2, 0)
        grid.addWidget(self.status_combo, 2, 1)
        grid.addWidget(QLabel("الموضوع:"), 2, 2)
        grid.addWidget(self.topic_input, 2, 3)

        form_layout.addLayout(grid)
        form_layout.addWidget(QLabel("ملاحظات:"))
        form_layout.addWidget(self.notes_input)

        btns = QHBoxLayout()
        self.btn_add = QPushButton("حفظ المتابعة")
        self.btn_update = QPushButton("تحديث المحدد")
        self.btn_mark_booked = QPushButton("تحويل إلى: تم حجز موعد")
        self.btn_delete = QPushButton("حذف")
        self.btn_clear = QPushButton("تفريغ")

        self.btn_add.clicked.connect(self.save_followup)
        self.btn_update.clicked.connect(self.update_followup)
        self.btn_mark_booked.clicked.connect(self.mark_as_booked)
        self.btn_delete.clicked.connect(self.delete_followup)
        self.btn_clear.clicked.connect(self.clear_form)

        for b in (self.btn_add, self.btn_update, self.btn_mark_booked, self.btn_delete, self.btn_clear):
            btns.addWidget(b)
        btns.addStretch()
        form_layout.addLayout(btns)
        layout.addWidget(form_card)

        filter_bar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("بحث باسم المريض أو الهاتف أو الموضوع...")
        self.search_input.textChanged.connect(self.load_followups)

        self.filter_status = QComboBox()
        self.filter_status.addItem("كل الحالات")
        self.filter_status.addItems(self.STATUSES)
        self.filter_status.currentIndexChanged.connect(self.load_followups)

        filter_bar.addWidget(self.search_input, 2)
        filter_bar.addWidget(self.filter_status, 1)
        layout.addLayout(filter_bar)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([
            "ID", "المريض", "الهاتف", "القناة", "التاريخ", "الحالة", "الموضوع", "ملاحظات"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._on_select)
        layout.addWidget(self.table, 1)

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

    def _collect(self):
        patient = self.patient_combo.currentText().strip()
        if not patient:
            QMessageBox.warning(self, "تنبيه", "يرجى إدخال اسم المريض.")
            return None
        return (
            patient,
            self.phone_input.text().strip(),
            self.channel_combo.currentText(),
            self.followup_date.date().toString("yyyy-MM-dd"),
            self.status_combo.currentText(),
            self.topic_input.text().strip(),
            self.notes_input.toPlainText().strip(),
        )

    def save_followup(self):
        payload = self._collect()
        if not payload:
            return
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO crm_followups (patient_name, phone, channel, follow_up_date, status, topic, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                payload,
            )
            conn.commit()
        self.clear_form()
        self.refresh_all()

    def update_followup(self):
        if not self.selected_id:
            QMessageBox.information(self, "تنبيه", "اختر متابعة من الجدول أولاً.")
            return
        payload = self._collect()
        if not payload:
            return
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE crm_followups
                SET patient_name=?, phone=?, channel=?, follow_up_date=?, status=?, topic=?, notes=?
                WHERE id=?
                """,
                (*payload, self.selected_id),
            )
            conn.commit()
        self.refresh_all()

    def mark_as_booked(self):
        if not self.selected_id:
            QMessageBox.information(self, "تنبيه", "اختر متابعة من الجدول أولاً.")
            return
        with self._connect() as conn:
            conn.execute("UPDATE crm_followups SET status='تم حجز موعد' WHERE id=?", (self.selected_id,))
            conn.commit()
        self.refresh_all()

    def delete_followup(self):
        if not self.selected_id:
            return
        with self._connect() as conn:
            conn.execute("DELETE FROM crm_followups WHERE id=?", (self.selected_id,))
            conn.commit()
        self.clear_form()
        self.refresh_all()

    def clear_form(self):
        self.selected_id = None
        self.patient_combo.setCurrentText("")
        self.phone_input.clear()
        self.channel_combo.setCurrentIndex(0)
        self.followup_date.setDate(QDate.currentDate())
        self.status_combo.setCurrentIndex(0)
        self.topic_input.clear()
        self.notes_input.clear()
        self.table.clearSelection()

    def _on_select(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        row_id = int(self.table.item(rows[0].row(), 0).text())
        with self._connect() as conn:
            rec = conn.execute("SELECT * FROM crm_followups WHERE id=?", (row_id,)).fetchone()
        if not rec:
            return
        self.selected_id = rec["id"]
        self.patient_combo.setCurrentText(rec["patient_name"] or "")
        self.phone_input.setText(rec["phone"] or "")
        idx = self.channel_combo.findText(rec["channel"] or "")
        if idx >= 0:
            self.channel_combo.setCurrentIndex(idx)
        if rec["follow_up_date"]:
            self.followup_date.setDate(QDate.fromString(rec["follow_up_date"], "yyyy-MM-dd"))
        s_idx = self.status_combo.findText(rec["status"] or "")
        if s_idx >= 0:
            self.status_combo.setCurrentIndex(s_idx)
        self.topic_input.setText(rec["topic"] or "")
        self.notes_input.setPlainText(rec["notes"] or "")

    def load_followups(self):
        q = f"%{self.search_input.text().strip()}%"
        st = self.filter_status.currentText()
        sql = "SELECT * FROM crm_followups WHERE (patient_name LIKE ? OR phone LIKE ? OR topic LIKE ?)"
        params = [q, q, q]
        if st != "كل الحالات":
            sql += " AND status = ?"
            params.append(st)
        sql += " ORDER BY follow_up_date DESC, id DESC"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            all_rows = conn.execute("SELECT follow_up_date, status FROM crm_followups").fetchall()

        self.table.setRowCount(len(rows))
        for r_idx, rec in enumerate(rows):
            vals = [
                str(rec["id"]),
                rec["patient_name"] or "",
                rec["phone"] or "",
                rec["channel"] or "",
                rec["follow_up_date"] or "",
                rec["status"] or "",
                rec["topic"] or "",
                rec["notes"] or "",
            ]
            for c_idx, val in enumerate(vals):
                item = QTableWidgetItem(val)
                if c_idx == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r_idx, c_idx, item)

        today_str = date.today().isoformat()
        self.lbl_total.setText(str(len(all_rows)))
        self.lbl_due_today.setText(str(sum(1 for r in all_rows if r["follow_up_date"] == today_str)))
        self.lbl_booked.setText(str(sum(1 for r in all_rows if r["status"] == "تم حجز موعد")))
        self.lbl_no_reply.setText(str(sum(1 for r in all_rows if r["status"] in ("لم يرد", "مجدولة"))))

    def refresh_all(self):
        self._load_patients()
        self.load_followups()
