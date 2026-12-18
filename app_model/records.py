"""Load, query, and maintain API records in SQLite."""

from pathlib import Path
import sqlite3

import pandas as pd

TABLE = "records"


def load_csv(conn: sqlite3.Connection, csv_path: Path) -> int:
    """Replace the records table with CSV contents and return its row count."""
    df = pd.read_csv(csv_path)
    df.to_sql(TABLE, conn, if_exists="replace", index=False)
    return len(df)


def get_columns(conn: sqlite3.Connection) -> list[str]:
    """Return the column names of the records table."""
    cursor = conn.execute(f'SELECT * FROM "{TABLE}" LIMIT 0')
    return [column[0] for column in cursor.description or ()]


def get_all_records(conn: sqlite3.Connection) -> pd.DataFrame:
    """Return every record with SQLite's row identifier as `row_id`."""
    return pd.read_sql_query(f'SELECT rowid AS row_id, * FROM "{TABLE}"', conn)


def count_records(conn: sqlite3.Connection) -> int:
    """Return the number of records."""
    return conn.execute(f'SELECT COUNT(*) FROM "{TABLE}"').fetchone()[0]


def _check_column(conn: sqlite3.Connection, column: str) -> None:
    """Reject column names that are not part of the records table."""
    if column not in get_columns(conn):
        raise ValueError(f"Unknown column: {column}")


def _quote_column(column: str) -> str:
    """Quote a validated SQL identifier."""
    return '"' + column.replace('"', '""') + '"'


def search_records(conn: sqlite3.Connection, column: str, text: str) -> pd.DataFrame:
    """Find records whose selected column contains the supplied text."""
    _check_column(conn, column)
    sql = f'SELECT rowid AS row_id, * FROM "{TABLE}" WHERE {_quote_column(column)} LIKE ?'
    return pd.read_sql_query(sql, conn, params=(f"%{text}%",))


def add_record(conn: sqlite3.Connection, values: dict[str, object]) -> None:
    """Insert one record from a mapping of column names to values."""
    if not values:
        raise ValueError("At least one record value is required.")
    for column in values:
        _check_column(conn, column)
    columns = ", ".join(_quote_column(column) for column in values)
    placeholders = ", ".join("?" for _ in values)
    conn.execute(
        f'INSERT INTO "{TABLE}" ({columns}) VALUES ({placeholders})',
        tuple(values.values()),
    )
    conn.commit()


def update_record(
    conn: sqlite3.Connection,
    row_id: int,
    column: str,
    value: object,
) -> int:
    """Update one column for one row; return the number of changed rows."""
    _check_column(conn, column)
    cursor = conn.execute(
        f'UPDATE "{TABLE}" SET {_quote_column(column)} = ? WHERE rowid = ?',
        (value, row_id),
    )
    conn.commit()
    return cursor.rowcount


def delete_record(conn: sqlite3.Connection, row_id: int) -> int:
    """Delete one row by its SQLite row identifier and return the deleted count."""
    cursor = conn.execute(f'DELETE FROM "{TABLE}" WHERE rowid = ?', (row_id,))
    conn.commit()
    return cursor.rowcount


class RecordStore:
    """One database connection plus every operation on the records table.

    The pages create one RecordStore and call its methods, so they never
    pass `conn` around or write SQL themselves.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def columns(self) -> list[str]:
        """Return the column names."""
        return get_columns(self.conn)

    def all(self) -> pd.DataFrame:
        """Return every record."""
        return get_all_records(self.conn)

    def count(self) -> int:
        """Return how many records there are."""
        return count_records(self.conn)

    def search(self, column: str, text: str) -> pd.DataFrame:
        """Return records whose column contains the text."""
        return search_records(self.conn, column, text)

    def add(self, values: dict[str, object]) -> None:
        """Insert one record."""
        add_record(self.conn, values)

    def update(self, row_id: int, column: str, value: object) -> int:
        """Change one value; return how many rows changed."""
        return update_record(self.conn, row_id, column, value)

    def delete(self, row_id: int) -> int:
        """Delete one record; return how many rows were deleted."""
        return delete_record(self.conn, row_id)

    def close(self) -> None:
        """Close the connection."""
        self.conn.close()
