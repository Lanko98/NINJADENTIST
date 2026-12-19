import os
import sqlite3
from pathlib import Path


APP_FOLDER = "NinjaDentist"


def get_data_directory():
    app_data = os.environ.get("APPDATA")

    if app_data:
        data_dir = Path(app_data) / APP_FOLDER
    else:
        data_dir = Path.home() / APP_FOLDER

    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_database_path():
    return get_data_directory() / "ninja_dentist.db"


def get_connection():
    connection = sqlite3.connect(str(get_database_path()))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():

    with get_connection() as connection:

        # =====================================
        # DATABASE VERSION
        # =====================================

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

        # =====================================
        # CLINIC SETTINGS
        # =====================================

        connection.execute("""
            CREATE TABLE IF NOT EXISTS clinic_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_key TEXT NOT NULL UNIQUE,
                setting_value TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # =====================================
        # AUDIT LOG
        # =====================================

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

        # =====================================
        # PATIENTS
        # =====================================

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

        # =====================================
        # GENERAL MEDICAL HISTORY
        # =====================================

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
                FOREIGN KEY(patient_id)
                REFERENCES patients(id)
            )
        """)

        # =====================================
        # DENTAL HISTORY
        # =====================================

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
                FOREIGN KEY(patient_id)
                REFERENCES patients(id)
            )
        """)

        # =====================================
        # CLINICAL VISITS
        # =====================================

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
                FOREIGN KEY(patient_id)
                REFERENCES patients(id)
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

        # =====================================
        # VISIT ATTACHMENTS
        # =====================================

        connection.execute("""
            CREATE TABLE IF NOT EXISTS visit_attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visit_id INTEGER NOT NULL,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT,
                description TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(visit_id)
                REFERENCES clinical_visits(id)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_attachments_visit
            ON visit_attachments(visit_id)
        """)

        # =====================================
        # APPOINTMENTS
        # =====================================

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
                FOREIGN KEY(patient_id)
                REFERENCES patients(id)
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

        # =====================================
        # ODONTOGRAM - CURRENT RECORDS
        # =====================================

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
                FOREIGN KEY(patient_id)
                REFERENCES patients(id),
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
            ON odontogram_records(
                dentition,
                tooth_number
            )
        """)

        # =====================================
        # ODONTOGRAM - CHANGE HISTORY
        # =====================================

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
                FOREIGN KEY(patient_id)
                REFERENCES patients(id)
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


        # =====================================
        # TREATMENT PLANS
        # =====================================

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
                FOREIGN KEY(patient_id)
                    REFERENCES patients(id)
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

        # =====================================
        # TREATMENT PLAN ITEMS
        # =====================================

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
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_plan_items_plan
            ON treatment_plan_items(plan_id, sequence)
        """)

        # =====================================
        # INVOICES & PATIENT ACCOUNTS
        # =====================================

        connection.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT NOT NULL UNIQUE,
                patient_id INTEGER NOT NULL,
                treatment_plan_id INTEGER,
                visit_id INTEGER,
                invoice_date TEXT NOT NULL,
                due_date TEXT,
                subtotal REAL NOT NULL DEFAULT 0,
                discount REAL NOT NULL DEFAULT 0,
                tax_amount REAL NOT NULL DEFAULT 0,
                total_amount REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'غير مدفوعة',
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(patient_id) REFERENCES patients(id),
                FOREIGN KEY(treatment_plan_id) REFERENCES treatment_plans(id),
                FOREIGN KEY(visit_id) REFERENCES clinical_visits(id)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_invoices_patient
            ON invoices(patient_id, invoice_date)
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS invoice_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id INTEGER NOT NULL,
                tooth_number TEXT,
                item_description TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                unit_price REAL NOT NULL DEFAULT 0,
                line_total REAL NOT NULL DEFAULT 0,
                FOREIGN KEY(invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_invoice_items_invoice
            ON invoice_items(invoice_id)
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id INTEGER NOT NULL,
                patient_id INTEGER NOT NULL,
                payment_date TEXT NOT NULL,
                amount REAL NOT NULL,
                payment_method TEXT NOT NULL DEFAULT 'نقدي',
                reference_number TEXT,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(invoice_id) REFERENCES invoices(id),
                FOREIGN KEY(patient_id) REFERENCES patients(id)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_payments_patient
            ON payments(patient_id, payment_date)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_payments_invoice
            ON payments(invoice_id)
        """)

        # =====================================
        # TREASURY, EXPENSES & REVENUES
        # =====================================

        connection.execute("""
            CREATE TABLE IF NOT EXISTS treasury_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                account_type TEXT NOT NULL DEFAULT 'نقدي',
                opening_balance REAL NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            INSERT OR IGNORE INTO treasury_accounts (name, account_type, opening_balance, notes)
            VALUES
                ('الخزينة الرئيسية', 'نقدي', 0, 'صندوق العيادة اليومي'),
                ('الحساب البنكي', 'بنكي', 0, 'حساب التحويلات والبطاقات')
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS treasury_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER NOT NULL,
                tx_date TEXT NOT NULL,
                tx_type TEXT NOT NULL,
                category TEXT NOT NULL,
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
            CREATE INDEX IF NOT EXISTS idx_treasury_tx_date
            ON treasury_transactions(tx_date, account_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_treasury_tx_type
            ON treasury_transactions(tx_type, category)
        """)

        # =====================================
        # DATABASE VERSION UPDATE
        # =====================================

        connection.execute("""
            UPDATE schema_info
           SET version = 7
           WHERE id = 1 AND version < 7
        """)

        connection.commit()


# =====================================
# SAVE CLINIC SETTING
# =====================================

def save_setting(key, value):

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO clinic_settings (
                setting_key,
                setting_value,
                updated_at
            )
            VALUES (?, ?, CURRENT_TIMESTAMP)

            ON CONFLICT(setting_key)
            DO UPDATE SET
                setting_value = excluded.setting_value,
                updated_at = CURRENT_TIMESTAMP
        """, (key, str(value)))

        connection.commit()


# =====================================
# GET CLINIC SETTING
# =====================================

def get_setting(key, default=""):

    with get_connection() as connection:

        result = connection.execute("""
            SELECT setting_value
            FROM clinic_settings
            WHERE setting_key = ?
        """, (key,)).fetchone()

        if result:
            return result["setting_value"]

        return default
