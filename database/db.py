import os
import sqlite3
from pathlib import Path


APP_FOLDER = "NinjaDentist"
DATABASE_NAME = "ninja_dentist.db"
DATABASE_VERSION = 9


# =====================================================
# DATABASE PATHS
# =====================================================

def get_data_directory():
    app_data = os.environ.get("APPDATA")

    if app_data:
        data_dir = Path(app_data) / APP_FOLDER
    else:
        data_dir = Path.home() / APP_FOLDER

    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_database_path():
    return get_data_directory() / DATABASE_NAME


def get_connection():
    connection = sqlite3.connect(str(get_database_path()))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


# =====================================================
# DATABASE HELPERS
# =====================================================

def _table_columns(connection, table_name):
    rows = connection.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    return {row["name"] for row in rows}


def _add_column_if_missing(connection, table_name, column_name, definition):
    columns = _table_columns(connection, table_name)

    if column_name not in columns:
        connection.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}"
        )


def _create_base_tables(connection):
    # =================================================
    # DATABASE VERSION
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS schema_info (
            id INTEGER PRIMARY KEY,
            version INTEGER NOT NULL
        )
    """)

    connection.execute("""
        INSERT OR IGNORE INTO schema_info (id, version)
        VALUES (1, 1)
    """)

    # =================================================
    # CLINIC SETTINGS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS clinic_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            setting_key TEXT NOT NULL UNIQUE,
            setting_value TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # =================================================
    # AUDIT LOG
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            module TEXT,
            record_id INTEGER,
            details TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_audit_module
        ON audit_log(module, created_at)
    """)

    # =================================================
    # PATIENTS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_code TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            phone TEXT,
            gender TEXT,
            date_of_birth TEXT,
            address TEXT,
            notes TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_patients_name
        ON patients(full_name)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_patients_phone
        ON patients(phone)
    """)

    # =================================================
    # GENERAL MEDICAL HISTORY
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS patient_medical_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL UNIQUE,
            chronic_conditions TEXT,
            current_medications TEXT,
            allergies TEXT,
            previous_surgeries TEXT,
            family_history TEXT,
            bleeding_disorders TEXT,
            pregnancy_status TEXT,
            other_medical_notes TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        )
    """)

    # =================================================
    # DENTAL HISTORY
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS patient_dental_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL UNIQUE,
            previous_dental_treatments TEXT,
            previous_extractions TEXT,
            previous_root_canals TEXT,
            previous_implants TEXT,
            previous_orthodontics TEXT,
            dental_habits TEXT,
            previous_treatment_complications TEXT,
            dental_notes TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        )
    """)

    # =================================================
    # CLINICAL VISITS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS clinical_visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            visit_date TEXT NOT NULL,
            visit_time TEXT,
            chief_complaint TEXT,
            clinical_examination TEXT,
            diagnosis TEXT,
            treatment_performed TEXT,
            prescriptions TEXT,
            recommendations TEXT,
            clinical_notes TEXT,
            blood_pressure TEXT,
            pulse TEXT,
            blood_glucose TEXT,
            temperature TEXT,
            dentist_name TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_visits_patient
        ON clinical_visits(patient_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_visits_date
        ON clinical_visits(visit_date)
    """)

    # =================================================
    # VISIT ATTACHMENTS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS visit_attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            visit_id INTEGER NOT NULL,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_type TEXT,
            description TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(visit_id) REFERENCES clinical_visits(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_attachments_visit
        ON visit_attachments(visit_id)
    """)

    # =================================================
    # APPOINTMENTS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            appointment_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            dentist_name TEXT,
            appointment_type TEXT NOT NULL DEFAULT 'كشف',
            status TEXT NOT NULL DEFAULT 'محجوز',
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_appointments_date
        ON appointments(appointment_date, start_time)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_appointments_patient
        ON appointments(patient_id)
    """)

    # =================================================
    # ODONTOGRAM - CURRENT RECORDS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS odontogram_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            dentition TEXT NOT NULL,
            tooth_number TEXT NOT NULL,
            surface_code TEXT NOT NULL DEFAULT 'TOOTH',
            condition TEXT NOT NULL,
            notes TEXT,
            dentist_name TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id),
            UNIQUE (
                patient_id,
                dentition,
                tooth_number,
                surface_code
            )
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_odontogram_patient
        ON odontogram_records(patient_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_odontogram_tooth
        ON odontogram_records(dentition, tooth_number)
    """)

    # =================================================
    # ODONTOGRAM - CHANGE HISTORY
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS odontogram_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            dentition TEXT NOT NULL,
            tooth_number TEXT NOT NULL,
            surface_code TEXT NOT NULL,
            old_condition TEXT,
            new_condition TEXT NOT NULL,
            old_notes TEXT,
            new_notes TEXT,
            dentist_name TEXT,
            changed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_odontogram_history_patient
        ON odontogram_history(patient_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_odontogram_history_tooth
        ON odontogram_history(
            dentition,
            tooth_number,
            surface_code
        )
    """)


def _create_treatment_tables(connection):
    # =================================================
    # TREATMENT PLANS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS treatment_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            plan_title TEXT NOT NULL,
            diagnosis TEXT,
            dentist_name TEXT,
            created_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'مسودة',
            total_estimated REAL NOT NULL DEFAULT 0,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_treatment_plans_patient
        ON treatment_plans(patient_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_treatment_plans_status
        ON treatment_plans(status)
    """)

    # =================================================
    # TREATMENT PLAN ITEMS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS treatment_plan_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id INTEGER NOT NULL,
            tooth_number TEXT,
            procedure_name TEXT NOT NULL,
            description TEXT,
            priority TEXT DEFAULT 'عادي',
            status TEXT NOT NULL DEFAULT 'مخطط',
            estimated_cost REAL NOT NULL DEFAULT 0,
            sequence INTEGER NOT NULL DEFAULT 0,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(plan_id)
                REFERENCES treatment_plans(id)
                ON DELETE CASCADE
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_plan_items_plan
        ON treatment_plan_items(plan_id, sequence)
    """)


def _create_finance_tables(connection):
    # =================================================
    # INVOICES
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT NOT NULL UNIQUE,
            patient_id INTEGER NOT NULL,
            treatment_plan_id INTEGER,
            invoice_date TEXT NOT NULL,
            subtotal REAL NOT NULL DEFAULT 0,
            discount REAL NOT NULL DEFAULT 0,
            tax_amount REAL NOT NULL DEFAULT 0,
            total_amount REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'غير مدفوعة',
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id),
            FOREIGN KEY(treatment_plan_id)
                REFERENCES treatment_plans(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_invoices_patient
        ON invoices(patient_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_invoices_date
        ON invoices(invoice_date)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_invoices_status
        ON invoices(status)
    """)

    # =================================================
    # INVOICE ITEMS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS invoice_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            tooth_number TEXT,
            item_description TEXT NOT NULL,
            quantity REAL NOT NULL DEFAULT 1,
            unit_price REAL NOT NULL DEFAULT 0,
            line_total REAL NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(invoice_id)
                REFERENCES invoices(id)
                ON DELETE CASCADE
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_invoice_items_invoice
        ON invoice_items(invoice_id)
    """)

    # =================================================
    # PAYMENTS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            patient_id INTEGER NOT NULL,
            payment_date TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            payment_method TEXT,
            reference_number TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(invoice_id) REFERENCES invoices(id),
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_payments_invoice
        ON payments(invoice_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_payments_patient
        ON payments(patient_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_payments_date
        ON payments(payment_date)
    """)


def _create_treasury_tables(connection):
    # =================================================
    # TREASURY ACCOUNTS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS treasury_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            account_type TEXT NOT NULL DEFAULT 'نقدية',
            opening_balance REAL NOT NULL DEFAULT 0,
            is_active INTEGER NOT NULL DEFAULT 1,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # =================================================
    # TREASURY TRANSACTIONS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS treasury_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL,
            tx_date TEXT NOT NULL,
            tx_type TEXT NOT NULL,
            category TEXT,
            amount REAL NOT NULL,
            reference_number TEXT,
            source_module TEXT,
            source_id INTEGER,
            description TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(account_id) REFERENCES treasury_accounts(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_treasury_account
        ON treasury_transactions(account_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_treasury_date
        ON treasury_transactions(tx_date)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_treasury_source
        ON treasury_transactions(source_module, source_id)
    """)

    # إنشاء خزينة افتراضية عند عدم وجود أي خزائن
    connection.execute("""
        INSERT INTO treasury_accounts (
            name,
            account_type,
            opening_balance,
            is_active
        )
        SELECT 'الخزينة الرئيسية', 'نقدية', 0, 1
        WHERE NOT EXISTS (
            SELECT 1 FROM treasury_accounts
        )
    """)


def _create_insurance_tables(connection):
    # =================================================
    # INSURANCE COMPANIES
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS insurance_companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            code TEXT,
            phone TEXT,
            coverage_percent REAL NOT NULL DEFAULT 0,
            discount_percent REAL NOT NULL DEFAULT 0,
            payment_terms_days INTEGER NOT NULL DEFAULT 30,
            notes TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # =================================================
    # PATIENT INSURANCE POLICIES
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS patient_insurance_policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            company_id INTEGER NOT NULL,
            policy_number TEXT NOT NULL,
            member_id TEXT,
            annual_limit REAL NOT NULL DEFAULT 0,
            expiry_date TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id),
            FOREIGN KEY(company_id) REFERENCES insurance_companies(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_patient_policies_patient
        ON patient_insurance_policies(patient_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_patient_policies_company
        ON patient_insurance_policies(company_id)
    """)

    # =================================================
    # INSURANCE CLAIMS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS insurance_claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            claim_number TEXT NOT NULL UNIQUE,
            invoice_id INTEGER NOT NULL,
            patient_id INTEGER NOT NULL,
            company_id INTEGER NOT NULL,
            claim_date TEXT NOT NULL,
            claimed_amount REAL NOT NULL DEFAULT 0,
            approved_amount REAL NOT NULL DEFAULT 0,
            patient_share REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'مقدمة',
            notes TEXT,
            settlement_date TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(invoice_id) REFERENCES invoices(id),
            FOREIGN KEY(patient_id) REFERENCES patients(id),
            FOREIGN KEY(company_id) REFERENCES insurance_companies(id)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_claims_invoice
        ON insurance_claims(invoice_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_claims_patient
        ON insurance_claims(patient_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_claims_company
        ON insurance_claims(company_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_claims_status
        ON insurance_claims(status)
    """)


def _create_inventory_tables(connection):
    # =================================================
    # INVENTORY ITEMS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS inventory_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT DEFAULT 'عام',
            unit TEXT DEFAULT 'قطعة',
            current_stock REAL NOT NULL DEFAULT 0,
            reorder_level REAL NOT NULL DEFAULT 5,
            unit_cost REAL NOT NULL DEFAULT 0,
            expiry_date TEXT,
            supplier_name TEXT,
            notes TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_inventory_items_name
        ON inventory_items(name)
    """)

    # =================================================
    # INVENTORY TRANSACTIONS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS inventory_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            tx_date TEXT NOT NULL DEFAULT (date('now')),
            tx_type TEXT NOT NULL, -- 'توريد' | 'صرف' | 'تسوية'
            quantity REAL NOT NULL,
            unit_cost REAL NOT NULL DEFAULT 0,
            total_cost REAL NOT NULL DEFAULT 0,
            reference_number TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(item_id) REFERENCES inventory_items(id) ON DELETE RESTRICT
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_inventory_tx_item_date
        ON inventory_transactions(item_id, tx_date)
    """)

    # =================================================
    # EMPLOYEES & PAYOUTS
    # =================================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_code TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            specialty TEXT,
            phone TEXT,
            salary_type TEXT NOT NULL DEFAULT 'ثابت',
            base_salary REAL NOT NULL DEFAULT 0,
            commission_percent REAL NOT NULL DEFAULT 0,
            hire_date TEXT,
            notes TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_employees_active_role
        ON employees(is_active, role)
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS employee_payouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            payout_date TEXT NOT NULL DEFAULT (date('now')),
            payout_type TEXT NOT NULL,
            amount REAL NOT NULL DEFAULT 0,
            reference_number TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(employee_id) REFERENCES employees(id) ON DELETE RESTRICT
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_employee_payouts_emp_date
        ON employee_payouts(employee_id, payout_date)
    """)


def _apply_safe_migrations(connection):
    """
    إضافة الأعمدة الجديدة للجداول الموجودة مسبقاً
    دون حذف بيانات أو إعادة إنشاء الجداول القديمة.
    """

    # حقول إضافية محتملة في إعدادات العيادة
    _add_column_if_missing(
        connection, "clinic_settings", "updated_at",
        "TEXT DEFAULT CURRENT_TIMESTAMP"
    )

    # ضمان وجود حقول التحديث في الجداول الأساسية
    for table in (
        "patients",
        "appointments",
        "clinical_visits",
    ):
        _add_column_if_missing(
            connection, table, "updated_at",
            "TEXT DEFAULT CURRENT_TIMESTAMP"
        )

    # ضمان حقول التأمين في حالة وجود نسخة قديمة من الجداول
    _add_column_if_missing(
        connection, "insurance_claims", "settlement_date", "TEXT"
    )

    _add_column_if_missing(
        connection, "insurance_claims", "updated_at",
        "TEXT DEFAULT CURRENT_TIMESTAMP"
    )

    _add_column_if_missing(
        connection, "insurance_companies", "is_active",
        "INTEGER NOT NULL DEFAULT 1"
    )

    _add_column_if_missing(
        connection, "patient_insurance_policies", "is_active",
        "INTEGER NOT NULL DEFAULT 1"
    )

    # ضمان حقول المخازن في حالة وجود نسخة قديمة من الجداول
    _add_column_if_missing(
        connection, "inventory_items", "expiry_date", "TEXT"
    )

    _add_column_if_missing(
        connection, "inventory_items", "supplier_name", "TEXT"
    )

    _add_column_if_missing(
        connection, "inventory_items", "is_active",
        "INTEGER NOT NULL DEFAULT 1"
    )

    _add_column_if_missing(
        connection, "inventory_items", "updated_at",
        "TEXT DEFAULT CURRENT_TIMESTAMP"
    )


# =====================================================
# INITIALIZE DATABASE
# =====================================================

def initialize_database():
    with get_connection() as connection:

        # الجداول الأساسية
        _create_base_tables(connection)

        # الوحدات التشغيلية
        _create_treatment_tables(connection)
        _create_finance_tables(connection)
        _create_treasury_tables(connection)
        _create_insurance_tables(connection)
        _create_inventory_tables(connection)

        # ترحيلات آمنة
        _apply_safe_migrations(connection)

        # =================================================
        # DATABASE VERSION UPDATE
        # =================================================

        connection.execute("""
            UPDATE schema_info
            SET version = ?
            WHERE id = 1 AND version < ?
        """, (DATABASE_VERSION, DATABASE_VERSION))

        connection.commit()


# =====================================================
# AUDIT LOG HELPER
# =====================================================

def add_audit_log(action, module, record_id=None, details=None):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO audit_log (
                action,
                module,
                record_id,
                details
            )
            VALUES (?, ?, ?, ?)
        """, (
            action,
            module,
            record_id,
            details
        ))
        connection.commit()


# =====================================================
# DATABASE BACKUP
# =====================================================

def backup_database(destination_path):
    """
    إنشاء نسخة احتياطية متسقة من قاعدة البيانات.
    """

    destination = Path(destination_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    source_connection = get_connection()
    backup_connection = sqlite3.connect(str(destination))

    try:
        source_connection.backup(backup_connection)
        backup_connection.commit()
    finally:
        backup_connection.close()
        source_connection.close()

    return destination


# =====================================================
# DATABASE RESTORE
# =====================================================

def restore_database(backup_path):
    """
    استعادة نسخة احتياطية بعد التحقق من سلامتها.
    """

    source_path = Path(backup_path)

    if not source_path.exists():
        raise FileNotFoundError("ملف النسخة الاحتياطية غير موجود.")

    test_connection = sqlite3.connect(str(source_path))

    try:
        result = test_connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if not result or result[0] != "ok":
            raise sqlite3.DatabaseError(
                "ملف النسخة الاحتياطية غير سليم."
            )

        tables = {
            row[0]
            for row in test_connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type='table'
            """).fetchall()
        }

        if "patients" not in tables or "schema_info" not in tables:
            raise sqlite3.DatabaseError(
                "الملف المحدد ليس قاعدة بيانات NinjaDentist صالحة."
            )

    finally:
        test_connection.close()

    destination_connection = get_connection()
    source_connection = sqlite3.connect(str(source_path))

    try:
        source_connection.backup(destination_connection)
        destination_connection.commit()
    finally:
        source_connection.close()
        destination_connection.close()

    return True


# =====================================================
# DATABASE STATUS
# =====================================================

def get_database_version():
    with get_connection() as connection:
        row = connection.execute("""
            SELECT version
            FROM schema_info
            WHERE id = 1
        """).fetchone()

        return row["version"] if row else 0


def check_database_integrity():
    with get_connection() as connection:
        result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        return result[0] if result else "unknown"
# =====================================================
# CLINIC SETTINGS HELPERS
# =====================================================
def get_setting(key, default=""):
    with get_connection() as connection:
        row = connection.execute("""
            SELECT setting_value
            FROM clinic_settings
            WHERE setting_key = ?
        """, (key,)).fetchone()
        if row and row["setting_value"] is not None:
            return row["setting_value"]
        return default


def save_setting(key, value):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO clinic_settings (
                setting_key,
                setting_value,
                updated_at
            )
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(setting_key) DO UPDATE SET
                setting_value = excluded.setting_value,
                updated_at = CURRENT_TIMESTAMP
        """, (key, str(value) if value is not None else ""))
        connection.commit()
