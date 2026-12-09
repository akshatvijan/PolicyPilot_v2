
import sqlite3
from pathlib import Path


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[3]

# Database storage directory
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# SQLite database file
DB_PATH = DATA_DIR / "policypilot.db"


def get_connection():
    """Create and return a SQLite database connection."""

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def init_db():
    """Create the required database tables and indexes."""

    with get_connection() as conn:

        # Employee table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                employee_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                country TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)

        # HR policy registry
        conn.execute("""
            CREATE TABLE IF NOT EXISTS policies (
                document_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                country TEXT NOT NULL,
                version TEXT NOT NULL,
                effective_date TEXT NOT NULL,
                audience TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK(status IN ('active', 'superseded', 'withdrawn')),
                file_path TEXT NOT NULL,
                uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Composite index for country and status filtering
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_policy_country_status
            ON policies(country, status)
        """)

        conn.commit()

    print("Database initialized successfully!")


if __name__ == "__main__":
    init_db()
