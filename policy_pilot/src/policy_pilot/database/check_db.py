
from policy_pilot.database.db import get_connection


def check_database():

    with get_connection() as conn:

        # Check tables
        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """).fetchall()

        print("\nDatabase Tables:")
        for table in tables:
            print(table["name"])

        # Check indexes
        indexes = conn.execute("""
            SELECT name, tbl_name
            FROM sqlite_master
            WHERE type = 'index'
              AND name NOT LIKE 'sqlite_%'
        """).fetchall()

        print("\nDatabase Indexes:")
        for index in indexes:
            print(index["name"], "->", index["tbl_name"])


if __name__ == "__main__":
    check_database()
