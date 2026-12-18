"""Create database tables used by the application."""

import sqlite3


def create_user_table(conn: sqlite3.Connection) -> None:
    """Create the users table if it does not exist."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role          TEXT NOT NULL DEFAULT 'user'
        )
        """
    )
    conn.commit()
