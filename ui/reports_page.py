import csv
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
    QDateEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QFileDialog,
    QMessageBox,
)

from database import db as db_module


class ReportsPage(QWidget):
    """لوحة التقارير والإحصائيات مع تصدير CSV."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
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

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        # شريط الفترة والتصدير
        bar = QHBoxLayout()
        bar.addWidget(QLabel("من تاريخ:"))
        self.from_date = QDateEdit()
        self.from_date.setCalendarPopup(True)
        self.from_date.setDate(QDate(date.today().year, date.today().month, 1))
        bar.addWidget(self.from_date)

        bar.addWidget(QLabel("إلى تاريخ:"))
        self.to_date = QDateEdit()
        self.to_date.setCalendarPopup(True)
        self.to_date.setDate(QDate.currentDate())
        bar.addWidget(self.to_date)

        btn_run = QPushButton("تحديث التقرير")
        btn_run.clicked.connect(self.refresh_all)
        bar.addWidget(btn_run)

        btn_export = QPushButton("تصدير CSV")
        btn_export.clicked.connect(self.export_csv)
        bar.addWidget(btn_export)

        bar.addStretch()
        layout.addLayout(bar)

        # بطاقات المؤشرات
        grid = QGridLayout()
        grid.setSpacing(14)
        self.lbl_patients = self._card("إجمالي المرضى", "0", grid, 0, 0)
        self.lbl_appointments = self._card("المواعيد", "0", grid, 0, 1)
        self.lbl_lab_orders = self._card("طلبات المعامل", "0", grid, 0, 2)
        self.lbl_lab_cost = self._card("تكلفة المعامل", "0.00", grid, 0, 3)

        self.lbl_crm_total = self._card("متابعات CRM", "0", grid, 1, 0)
        self.lbl_crm_booked = self._card("حجوزات من CRM", "0", grid, 1, 1)
        self.lbl_visits = self._card("الزيارات الإكلينيكية", "0", grid, 1, 2)
        self.lbl_plans = self._card("خطط العلاج", "0", grid, 1, 3)
        layout.addLayout(grid)

        # جدول ملخص حسب القسم
        card = QFrame()
        card.setObjectName("ContentCard")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(18, 18, 18, 18)

        title = QLabel("ملخص أداء الأقسام")
        title.setObjectName("SectionTitle")
        c_layout.addWidget(title)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["القسم / المؤشر", "العدد / القيمة", "ملاحظة"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)
        layout.addWidget(card, 1)

    def _card(self, title: str, value: str, grid: QGridLayout, r: int, c: int) -> QLabel:
        frame = QFrame()
        frame.setObjectName("StatCard")
        v = QVBoxLayout(frame)
        v.setContentsMargins(16, 14, 16, 14)
        t = QLabel(title)
        t.setObjectName("StatTitle")
        val = QLabel(value)
        val.setObjectName("StatValue")
        v.addWidget(t)
        v.addWidget(val)
        grid.addWidget(frame, r, c)
        return val

    def _safe_count(self, conn: sqlite3.Connection, table: str) -> int:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if table not in tables:
            return 0
        return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

    def refresh_all(self):
        d_from = self.from_date.date().toString("yyyy-MM-dd")
        d_to = self.to_date.date().toString("yyyy-MM-dd")

        with self._connect() as conn:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}

            patients_cnt = self._safe_count(conn, "patients")
            appointments_cnt = self._safe_count(conn, "appointments")
            visits_cnt = self._safe_count(conn, "clinical_visits")
            plans_cnt = self._safe_count(conn, "treatment_plans")

            lab_cnt = 0
            lab_cost = 0.0
            if "lab_orders" in tables:
                row = conn.execute(
                    "SELECT COUNT(*), COALESCE(SUM(cost), 0) FROM lab_orders WHERE date(COALESCE(sent_date, created_at)) BETWEEN ? AND ?",
                    (d_from, d_to),
                ).fetchone()
                lab_cnt, lab_cost = int(row[0]), float(row[1])

            crm_cnt = 0
            crm_booked = 0
            if "crm_followups" in tables:
                crm_cnt = int(
                    conn.execute(
                        "SELECT COUNT(*) FROM crm_followups WHERE date(COALESCE(follow_up_date, created_at)) BETWEEN ? AND ?",
                        (d_from, d_to),
                    ).fetchone()[0]
                )
                crm_booked = int(
                    conn.execute(
                        "SELECT COUNT(*) FROM crm_followups WHERE status='تم حجز موعد' AND date(COALESCE(follow_up_date, created_at)) BETWEEN ? AND ?",
                        (d_from, d_to),
                    ).fetchone()[0]
                )

        self.lbl_patients.setText(str(patients_cnt))
        self.lbl_appointments.setText(str(appointments_cnt))
        self.lbl_lab_orders.setText(str(lab_cnt))
        self.lbl_lab_cost.setText(f"{lab_cost:.2f}")
        self.lbl_crm_total.setText(str(crm_cnt))
        self.lbl_crm_booked.setText(str(crm_booked))
        self.lbl_visits.setText(str(visits_cnt))
        self.lbl_plans.setText(str(plans_cnt))

        rows = [
            ("إجمالي المرضى المسجلين", str(patients_cnt), "قاعدة بيانات العيادة"),
            ("إجمالي المواعيد", str(appointments_cnt), "سجل المواعيد"),
            ("الزيارات الإكلينيكية", str(visits_cnt), "سجل الزيارات"),
            ("خطط العلاج", str(plans_cnt), "الخطط المسجلة"),
            (f"طلبات المعامل ({d_from} إلى {d_to})", str(lab_cnt), f"إجمالي التكلفة: {lab_cost:.2f}"),
            (f"متابعات CRM ({d_from} إلى {d_to})", str(crm_cnt), f"تم تحويلها لحجز: {crm_booked}"),
        ]

        self.table.setRowCount(len(rows))
        for r_idx, (k, v, note) in enumerate(rows):
            self.table.setItem(r_idx, 0, QTableWidgetItem(k))
            self.table.setItem(r_idx, 1, QTableWidgetItem(v))
            self.table.setItem(r_idx, 2, QTableWidgetItem(note))

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "حفظ التقرير", "ninja_dentist_report.csv", "CSV Files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["القسم / المؤشر", "العدد / القيمة", "ملاحظة"])
            for r in range(self.table.rowCount()):
                writer.writerow([
                    self.table.item(r, 0).text() if self.table.item(r, 0) else "",
                    self.table.item(r, 1).text() if self.table.item(r, 1) else "",
                    self.table.item(r, 2).text() if self.table.item(r, 2) else "",
                ])
        QMessageBox.information(self, "تم التصدير", "تم حفظ ملف التقرير بنجاح.")
