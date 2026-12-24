
import sqlite3
from pathlib import Path

# Database always saves inside project folder
DB_NAME = Path(__file__).parent / "expenses.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def create_table():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            description TEXT DEFAULT '',
            date TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

    print(f"Database ready: {DB_NAME}")


create_table()
