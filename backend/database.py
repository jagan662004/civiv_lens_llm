

import sqlite3
from pathlib import Path


# Database location
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "grievances.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def create_table():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_text TEXT,
                main_issue TEXT NOT NULL,
                department TEXT NOT NULL,
                urgency INTEGER NOT NULL CHECK (urgency BETWEEN 1 AND 5),
                urgency_number_indicates TEXT NOT NULL,
                urgency_reason TEXT NOT NULL,
                recommended_action TEXT NOT NULL,

                -- Citizen GPS location (submission metadata)
                city TEXT,
                state TEXT,
                country TEXT,

                -- Actual location where the incident occurred
                incident_location TEXT,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Migrate existing databases without deleting records
        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(complaints)"
            ).fetchall()
        ]

        new_columns = {
            "city": "TEXT",
            "state": "TEXT",
            "country": "TEXT",
            "incident_location": "TEXT"
        }

        for column_name, column_type in new_columns.items():
            if column_name not in columns:
                connection.execute(
                    f"ALTER TABLE complaints ADD COLUMN "
                    f"{column_name} {column_type}"
                )

        connection.commit()
        print("Database initialized successfully!")

    finally:
        connection.close()


def save_complaint(complaint_text, grievance, location=None):
    connection = get_connection()

    location = location or {}

    try:
        cursor = connection.execute(
            """
            INSERT INTO complaints (
                complaint_text,
                main_issue,
                department,
                urgency,
                urgency_number_indicates,
                urgency_reason,
                recommended_action,
                city,
                state,
                country,
                incident_location
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                complaint_text,
                grievance.main_issue,
                grievance.department,
                grievance.urgency,
                grievance.urgency_number_indicates,
                grievance.urgency_reason,
                grievance.recommended_action,
                location.get("city"),
                location.get("state"),
                location.get("country"),
                grievance.incident_location
            )
        )

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_all_complaints():
    connection = get_connection()

    try:
        cursor = connection.execute("""
            SELECT *
            FROM complaints
            ORDER BY created_at DESC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def delete_complaint(complaint_id):
    connection = get_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM complaints WHERE id = ?",
            (complaint_id,)
        )

        connection.commit()
        return cursor.rowcount > 0

    finally:
        connection.close()


if __name__ == "__main__":
    create_table()

    complaints = get_all_complaints()

    print(f"\nTotal complaints: {len(complaints)}")

    for complaint in complaints:
        print(complaint)
