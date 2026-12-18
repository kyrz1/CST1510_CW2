"""Database connection helpers."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "DATA" / "app.db"


def connect_database(path: Path = DB_PATH) -> sqlite3.Connection:
    """Open or create the database and its parent directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path)
