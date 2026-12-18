"""Password hashing, account operations, and Week 9 user migration."""

import ast
import sqlite3
from pathlib import Path

import bcrypt


def generate_hash(password: str) -> str:
    """Hash a password with bcrypt and return the encoded hash."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def is_valid_hash(password: str, hashed: str) -> bool:
    """Check a password against its bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def add_user(
    conn: sqlite3.Connection,
    username: str,
    password_hash: str,
    role: str = "user",
) -> None:
    """Insert one user; raise IntegrityError if the username is already taken."""
    conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, password_hash, role),
    )
    conn.commit()


def get_user(conn: sqlite3.Connection, username: str) -> tuple | None:
    """Return one user row, or None when no matching username exists."""
    return conn.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()


def get_all_users(conn: sqlite3.Connection) -> list[tuple]:
    """Return all user rows."""
    return conn.execute(
        "SELECT id, username, password_hash, role FROM users"
    ).fetchall()


def update_role(conn: sqlite3.Connection, username: str, new_role: str) -> None:
    """Update a user's role."""
    conn.execute("UPDATE users SET role = ? WHERE username = ?", (new_role, username))
    conn.commit()


def delete_user(conn: sqlite3.Connection, username: str) -> None:
    """Delete one user by username."""
    conn.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()


def register_user(conn: sqlite3.Connection, username: str, password: str) -> tuple[bool, str]:
    """Register a user and return a success flag and displayable message."""
    username = username.strip()
    if not username:
        return False, "Username cannot be empty."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if len(password.encode("utf-8")) > 72:
        return False, "Password must be no more than 72 UTF-8 bytes."
    try:
        add_user(conn, username, generate_hash(password))
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    return True, "Registered. You can log in now."


def login_user(conn: sqlite3.Connection, username: str, password: str) -> tuple[bool, str]:
    """Check credentials without revealing whether a username exists."""
    user = get_user(conn, username.strip())
    if user is not None and is_valid_hash(password, user[2]):
        return True, "Welcome back!"
    return False, "Wrong username or password."


def migrate_users_file(conn: sqlite3.Connection, path: Path) -> int:
    """Import Week 9 `username,hash` lines, skipping usernames already in SQLite."""
    if not path.exists():
        return 0

    added = 0
    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            entry = line.rstrip("\r\n")
            if not entry:
                continue
            try:
                username, password_hash = entry.split(",", 1)
            except ValueError as error:
                raise ValueError(f"Invalid user record on line {line_number} of {path}.") from error
            if not username or not password_hash:
                raise ValueError(f"Invalid user record on line {line_number} of {path}.")
            if get_user(conn, username) is None:
                add_user(conn, username, password_hash)
                added += 1
    return added


def migrate_legacy_users_file(conn: sqlite3.Connection, path: Path) -> int:
    """Import the earlier `username:b'<bcrypt hash>'` format without modifying it."""
    if not path.exists():
        return 0

    added = 0
    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            entry = line.rstrip("\r\n")
            if not entry:
                continue
            try:
                username, encoded_hash = entry.split(":", 1)
                password_hash = ast.literal_eval(encoded_hash)
            except (ValueError, SyntaxError) as error:
                raise ValueError(
                    f"Invalid legacy user record on line {line_number} of {path}."
                ) from error

            if isinstance(password_hash, bytes):
                password_hash = password_hash.decode("ascii")
            if (
                not username
                or not isinstance(password_hash, str)
                or not password_hash.startswith(("$2a$", "$2b$", "$2y$"))
                or len(password_hash) != 60
            ):
                raise ValueError(
                    f"Invalid legacy user record on line {line_number} of {path}."
                )
            if get_user(conn, username) is None:
                add_user(conn, username, password_hash)
                added += 1
    return added
