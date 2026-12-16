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

        connection.execute("""
            CREATE TABLE IF NOT EXISTS clinic_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_key TEXT NOT NULL UNIQUE,
                setting_value TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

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

        connection.commit()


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

