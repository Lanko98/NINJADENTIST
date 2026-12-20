from ui.treatment_plans_page import TreatmentPlansPage
from ui.odontogram_page import OdontogramPage
from ui.appointments_page import AppointmentsPage
from ui.inventory_page import InventoryPage
from ui.employees_page import EmployeesPage
from ui.laboratory_page import LaboratoryPage
from ui.crm_page import CrmPage
from ui.reports_page import ReportsPage

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QStackedWidget,
    QGridLayout,
    QSizePolicy,
    QScrollArea,
    QTableWidget,
    QHeaderView,
)

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices

from config import (
    APP_NAME,
    APP_VERSION,
    WINDOW_MIN_WIDTH,
    WINDOW_MIN_HEIGHT,
)

from ui.clinic_setup_page import ClinicSetupPage
from ui.finance_page import FinancePage
from ui.treasury_page import TreasuryPage
from ui.insurance_page import InsurancePage
from ui.patients_page import PatientsPage
from ui.medical_records_page import MedicalRecordsPage
from ui.clinical_visits_page import ClinicalVisitsPage


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(
            WINDOW_MIN_WIDTH,
            WINDOW_MIN_HEIGHT
        )

        self.setLayoutDirection(Qt.RightToLeft)

        self.pages = {}
        self.page_widgets = {}
        self.nav_buttons = {}

        self.build_interface()
        self.show_page("dashboard")

    # ---------------------------------
    # Main Interface
    # ---------------------------------

    def build_interface(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = self.create_sidebar()
        main_layout.addWidget(self.sidebar)

        content_area = QWidget()
        content_area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        content_layout = QVBoxLayout(content_area)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.topbar = self.create_topbar()
        content_layout.addWidget(self.topbar)

        self.stack = QStackedWidget()
        self.stack.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        content_layout.addWidget(self.stack, 1)

        self.create_pages()

        main_layout.addWidget(content_area, 1)

    # ---------------------------------
    # Sidebar
    # ---------------------------------

    def create_sidebar(self):

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(245)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 18, 12, 12)
        layout.setSpacing(5)

        brand = QLabel("NINJA DENTIST")
        brand.setObjectName("Brand")
        brand.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("CLINIC MANAGEMENT")
        subtitle.setObjectName("BrandSubtitle")
        subtitle.setAlignment(Qt.AlignCenter)

        layout.addWidget(brand)
        layout.addWidget(subtitle)
        layout.addSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
        )

        menu_container = QWidget()
        menu_layout = QVBoxLayout(menu_container)
        menu_layout.setContentsMargins(0, 0, 0, 0)
        menu_layout.setSpacing(5)

        menu_items = [
            ("dashboard", "الرئيسية"),
            ("patients", "إدارة المرضى"),
            ("appointments", "المواعيد"),
            ("medical", "الملف الطبي"),
            ("clinical_visits", "الزيارات الإكلينيكية"),
            ("odontogram", "مخطط الأسنان"),
            ("treatment", "خطط العلاج"),
            ("finance", "الحسابات والمالية"),
            ("treasury", "الخزينة"),
            ("insurance", "التأمين والتعاقدات"),
            ("inventory", "المخازن"),
            ("employees", "الأطباء والموظفون"),
            ("laboratory", "المعامل"),
            ("crm", "متابعة المرضى CRM"),
            ("reports", "التقارير"),
            ("settings", "إعدادات العيادة"),
        ]

        for page_id, title in menu_items:

            button = QPushButton(title)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setMinimumHeight(43)

            button.clicked.connect(
                lambda checked=False, p=page_id:
                self.show_page(p)
            )

            self.nav_buttons[page_id] = button
            menu_layout.addWidget(button)

        menu_layout.addStretch()

        scroll.setWidget(menu_container)
        layout.addWidget(scroll, 1)

        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet(
            "color: #52657A; background-color: #52657A;"
        )

        layout.addWidget(separator)

        developer_title = QLabel("تطوير وتصميم البرنامج")
        developer_title.setObjectName("BrandSubtitle")
        developer_title.setAlignment(Qt.AlignCenter)

        developer_name = QLabel("د. محمود أبو العلا")
        developer_name.setObjectName("Brand")
        developer_name.setAlignment(Qt.AlignCenter)

        developer_brand = QLabel("Ninja Dentist")
        developer_brand.setObjectName("BrandSubtitle")
        developer_brand.setAlignment(Qt.AlignCenter)

        layout.addWidget(developer_title)
        layout.addWidget(developer_name)
        layout.addWidget(developer_brand)

        facebook_button = QPushButton(
            "تابعنا على Facebook"
        )

        facebook_button.setCursor(
            Qt.PointingHandCursor
        )

        facebook_button.setMinimumHeight(32)

        facebook_button.setStyleSheet("""
            QPushButton {
                color: #FFFFFF;
                background-color: #1877F2;
                border: none;
                border-radius: 5px;
                padding: 5px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #1265D8;
            }

            QPushButton:pressed {
                background-color: #0D55B8;
            }
        """)

        facebook_button.clicked.connect(
            self.open_facebook_page
        )

        layout.addWidget(facebook_button)

        version = QLabel(f"Version {APP_VERSION}")
        version.setObjectName("BrandSubtitle")
        version.setAlignment(Qt.AlignCenter)

        layout.addWidget(version)

        return sidebar

    # ---------------------------------
    # Facebook
    # ---------------------------------

    def open_facebook_page(self):

        QDesktopServices.openUrl(
            QUrl("https://www.facebook.com/cinesmile.clinic/")
        )

    # ---------------------------------
    # Top Bar
    # ---------------------------------

    def create_topbar(self):

        topbar = QFrame()
        topbar.setObjectName("TopBar")
        topbar.setMinimumHeight(65)

        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(25, 10, 25, 10)

        self.page_title = QLabel("الرئيسية")
        self.page_title.setObjectName("PageTitle")

        self.clinic_name_label = QLabel("عيادتي")
        self.clinic_name_label.setObjectName("Muted")

        layout.addWidget(self.page_title)
        layout.addStretch()
        layout.addWidget(self.clinic_name_label)

        return topbar

    # ---------------------------------
    # Create Pages
    # ---------------------------------

    def add_page(self, page_id, page, scrollable=False):
        """Register a page with optional responsive scrolling and text wrapping."""
        # Wrap labels so long Arabic/English text does not get clipped.
        for label in page.findChildren(QLabel):
            label.setWordWrap(True)
            label.setMinimumWidth(0)

        # Long table content wraps; scrollbars appear when needed.
        for table in page.findChildren(QTableWidget):
            table.setWordWrap(True)
            table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            table.verticalHeader().setSectionResizeMode(
                QHeaderView.ResizeToContents
            )

        page.setMinimumWidth(0)
        page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        if scrollable:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            container = scroll
        else:
            self.stack.addWidget(page)
            container = page

        self.pages[page_id] = container
        self.page_widgets[page_id] = page

    def create_pages(self):

        self.add_dashboard()

        # Core Pages (wrapped consistently for responsive layout)
        self.add_page("patients", PatientsPage(), scrollable=True)
        self.add_page("appointments", AppointmentsPage(), scrollable=True)
        self.add_page("medical", MedicalRecordsPage(), scrollable=True)
        self.add_page("clinical_visits", ClinicalVisitsPage(), scrollable=True)
        self.add_page("odontogram", OdontogramPage(), scrollable=False)
        self.add_page("treatment", TreatmentPlansPage(), scrollable=True)

        # Finance, Treasury, Insurance, Inventory & Employees Pages
        self.add_page("finance", FinancePage(), scrollable=True)
        self.add_page("treasury", TreasuryPage(), scrollable=True)
        self.add_page("insurance", InsurancePage(), scrollable=True)
        self.add_page("inventory", InventoryPage(), scrollable=True)
        self.add_page("employees", EmployeesPage(), scrollable=True)

        # Laboratory, CRM & Reports Pages
        self.add_page("laboratory", LaboratoryPage(), scrollable=True)
        self.add_page("crm", CrmPage(), scrollable=True)
        self.add_page("reports", ReportsPage(), scrollable=True)

        # Clinic Settings Page
        self.add_page("settings", ClinicSetupPage(), scrollable=True)

    # ---------------------------------
    # Dashboard
    # ---------------------------------

    def add_dashboard(self):

        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(20)

        welcome = QLabel("مرحباً بك في Ninja Dentist")
        welcome.setObjectName("PageTitle")

        description = QLabel(
            "نظام الإدارة المتكامل لعيادات ومراكز الأسنان"
        )
        description.setObjectName("Muted")

        layout.addWidget(welcome)
        layout.addWidget(description)

        stats_layout = QGridLayout()
        stats_layout.setSpacing(15)

        cards = [
            ("إجمالي المرضى", "0"),
            ("مواعيد اليوم", "0"),
            ("إيرادات اليوم", "0.00"),
            ("خطط علاج نشطة", "0"),
        ]

        for index, (title, value) in enumerate(cards):

            card = QFrame()
            card.setObjectName("StatCard")
            card.setMinimumHeight(125)

            card.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Fixed
            )

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(
                18, 18, 18, 18
            )

            title_label = QLabel(title)
            title_label.setObjectName("StatTitle")

            value_label = QLabel(value)
            value_label.setObjectName("StatValue")

            card_layout.addWidget(title_label)
            card_layout.addWidget(value_label)
            card_layout.addStretch()

            if not hasattr(self, "dashboard_value_labels"):
                self.dashboard_value_labels = {}
            self.dashboard_value_labels[index] = value_label

            stats_layout.addWidget(
                card,
                index // 2,
                index % 2
            )

        layout.addLayout(stats_layout)

        activity_card = QFrame()
        activity_card.setObjectName("ContentCard")

        activity_layout = QVBoxLayout(activity_card)
        activity_layout.setContentsMargins(
            20, 20, 20, 20
        )

        section_title = QLabel("النشاط اليومي")
        section_title.setObjectName("SectionTitle")

        activity_text = QLabel("جاري تحميل ملخص النشاط اليومي...")
        activity_text.setObjectName("Placeholder")
        activity_text.setWordWrap(True)
        self.dashboard_activity_label = activity_text

        activity_layout.addWidget(section_title)
        activity_layout.addSpacing(12)
        activity_layout.addWidget(activity_text)

        layout.addWidget(activity_card)
        layout.addStretch()

        self.add_page("dashboard", page, scrollable=True)
        self.refresh_dashboard()

    # ---------------------------------
    # Navigation
    # ---------------------------------


    def refresh_dashboard(self):
        """تحديث بطاقات اللوحة الرئيسية من قاعدة البيانات الفعلية."""
        labels = getattr(self, "dashboard_value_labels", None)
        if not labels:
            return
        try:
            from database.db import get_connection
            conn = get_connection()
        except Exception:
            return

        def _table_exists(name):
            row = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (name,),
            ).fetchone()
            return row is not None

        def _scalar(sql, params=(), default=0):
            try:
                row = conn.execute(sql, params).fetchone()
                if not row or row[0] is None:
                    return default
                return row[0]
            except Exception:
                return default

        try:
            patients_cnt = _scalar("SELECT COUNT(*) FROM patients", (), 0) if _table_exists("patients") else 0
            appt_today = (
                _scalar(
                    "SELECT COUNT(*) FROM appointments WHERE date(appointment_date) = date('now', 'localtime')",
                    (),
                    0,
                )
                if _table_exists("appointments")
                else 0
            )
            revenue_today = 0.0
            if _table_exists("payments"):
                revenue_today = float(
                    _scalar(
                        "SELECT COALESCE(SUM(amount), 0) FROM payments WHERE date(payment_date) = date('now', 'localtime')",
                        (),
                        0.0,
                    )
                )
            elif _table_exists("invoices"):
                revenue_today = float(
                    _scalar(
                        "SELECT COALESCE(SUM(paid_amount), 0) FROM invoices WHERE date(created_at) = date('now', 'localtime')",
                        (),
                        0.0,
                    )
                )
            active_plans = (
                _scalar(
                    "SELECT COUNT(*) FROM treatment_plans WHERE lower(COALESCE(status, '')) IN ('active', 'in_progress', 'open', 'نشطة', 'جارية')",
                    (),
                    0,
                )
                if _table_exists("treatment_plans")
                else 0
            )

            values = [
                f"{int(patients_cnt):,}",
                f"{int(appt_today):,}",
                f"{revenue_today:,.2f}",
                f"{int(active_plans):,}",
            ]
            for idx, text in enumerate(values):
                if idx in labels:
                    labels[idx].setText(text)

            if hasattr(self, "dashboard_activity_label") and self.dashboard_activity_label is not None:
                self.dashboard_activity_label.setText(
                    f"المرضى: {int(patients_cnt):,} | مواعيد اليوم: {int(appt_today):,} | "
                    f"إيرادات اليوم: {revenue_today:,.2f} | خطط علاج نشطة: {int(active_plans):,}"
                )
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def show_page(self, page_id):

        if page_id not in self.pages:
            return

        self.stack.setCurrentWidget(
            self.pages[page_id]
        )

        for key, button in self.nav_buttons.items():
            button.setChecked(key == page_id)

        titles = {
            "dashboard": "الرئيسية",
            "patients": "إدارة المرضى",
            "appointments": "المواعيد والحجوزات",
            "medical": "الملف الطبي",
            "clinical_visits": "الزيارات الإكلينيكية",
            "odontogram": "مخطط الأسنان",
            "treatment": "خطط العلاج",
            "finance": "الحسابات والمالية",
            "treasury": "الخزينة",
            "insurance": "التأمين والتعاقدات",
            "inventory": "المخازن",
            "employees": "الأطباء والموظفون",
            "laboratory": "المعامل",
            "crm": "متابعة المرضى",
            "reports": "التقارير",
            "settings": "إعدادات العيادة",
        }

        self.page_title.setText(
            titles.get(page_id, "")
        )

        if page_id == "settings":

            from database.db import get_setting

            name = get_setting(
                "clinic_name",
                "عيادتي"
            )

            self.clinic_name_label.setText(name)

        if page_id == "dashboard" and hasattr(self, "refresh_dashboard"):
            self.refresh_dashboard()

        page = self.page_widgets.get(page_id)
        if page is not None and hasattr(page, "refresh_all"):
            page.refresh_all()
