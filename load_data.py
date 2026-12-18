"""Load DATA/raw.csv and Week 9 users into the private SQLite database."""

from pathlib import Path

from app_model.db import connect_database
from app_model.records import count_records, load_csv
from app_model.schema import create_user_table
from app_model.users import migrate_legacy_users_file, migrate_users_file

DATA_FOLDER = Path(__file__).parent / "DATA"
LEGACY_USERS_FILE = Path(__file__).parent / "USERS_FILE"


def main() -> None:
    """Create the database schema and import local project data."""
    conn = connect_database()
    try:
        create_user_table(conn)

        csv_file = DATA_FOLDER / "raw.csv"
        if csv_file.exists():
            load_csv(conn, csv_file)
            print(f"Loaded {count_records(conn)} rows into the records table.")
        else:
            print("DATA/raw.csv not found - run fetch_data.py first.")

        moved = migrate_users_file(conn, DATA_FOLDER / "users.txt")
        print(f"Moved {moved} user(s) from users.txt into the users table.")
        legacy_moved = migrate_legacy_users_file(conn, LEGACY_USERS_FILE)
        if LEGACY_USERS_FILE.exists():
            print(f"Imported {legacy_moved} legacy user(s) from USERS_FILE.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
