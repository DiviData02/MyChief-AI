
import sqlite3
from pathlib import Path


DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "mychief.db"
)


def get_connection():

    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    return conn


def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    # Tasks table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            title TEXT NOT NULL,

            due_date TEXT,

            priority TEXT DEFAULT 'Medium',

            status TEXT DEFAULT 'Pending',

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            completed_at TIMESTAMP
        )
    """)

    # Safely add completed_at to existing databases
    cursor.execute("PRAGMA table_info(tasks)")

    columns = [
        column["name"]
        for column in cursor.fetchall()
    ]

    if "completed_at" not in columns:

        cursor.execute("""
            ALTER TABLE tasks
            ADD COLUMN completed_at TIMESTAMP
        """)

    # Reminders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reminders (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            title TEXT NOT NULL,

            reminder_date TEXT NOT NULL,

            status TEXT DEFAULT 'Pending',

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def get_dashboard_counts():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COUNT(*) AS total_tasks,
            SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END),
            SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END)
        FROM tasks
    """)

    task_counts = cursor.fetchone()

    cursor.execute("""
        SELECT COUNT(*) FROM reminders
    """)

    total_reminders = cursor.fetchone()[0]

    conn.close()

    return (
        task_counts[0] or 0,
        task_counts[1] or 0,
        task_counts[2] or 0,
        total_reminders or 0
    )


def fetch_tasks():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM tasks
        ORDER BY id DESC
    """)

    tasks = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return tasks


def fetch_reminders():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM reminders
        ORDER BY reminder_date ASC
    """)

    reminders = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return reminders
