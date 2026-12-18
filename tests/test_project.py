"""Focused tests for the Week 8–10 project functionality."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd
import requests

import fetch_data
from app_model.records import (
    add_record,
    count_records,
    delete_record,
    get_all_records,
    RecordStore,
    load_csv,
    search_records,
    update_record,
)
from app_model.schema import create_user_table
from app_model.users import (
    delete_user,
    get_all_users,
    get_user,
    login_user,
    migrate_legacy_users_file,
    migrate_users_file,
    register_user,
    update_role,
)


class FetchDataTests(unittest.TestCase):
    def test_get_data_returns_json_and_passes_timeout(self):
        response = Mock()
        response.json.return_value = {"features": []}
        with patch("fetch_data.requests.get", return_value=response) as get:
            self.assertEqual(fetch_data.get_data("https://example.test", {"q": 1}), {"features": []})
        get.assert_called_once_with("https://example.test", params={"q": 1}, timeout=15)
        response.raise_for_status.assert_called_once()

    def test_get_data_reports_request_failures(self):
        with patch("fetch_data.requests.get", side_effect=requests.Timeout("offline")):
            self.assertIsNone(fetch_data.get_data("https://example.test", {}))

    def test_make_table_normalizes_nested_records(self):
        table = fetch_data.make_table(
            {"features": [{"properties": {"mag": 3.2}}]}, "features"
        )
        self.assertEqual(table.loc[0, "properties_mag"], 3.2)

    def test_make_table_rejects_missing_records_key(self):
        with self.assertRaises(ValueError):
            fetch_data.make_table({}, "features")

    def test_tidy_data_selects_and_converts_earthquake_columns(self):
        table = pd.DataFrame(
            {
                "properties_mag": [4.1, None],
                "properties_place": ["Near town", "Other"],
                "properties_time": [0, 1000],
                "properties_magType": ["ml", "ml"],
                "properties_sig": [20, 10],
                "properties_tsunami": [0, 0],
                "geometry_coordinates": [[1, 2, 3], [4, 5, 6]],
                "unused": ["x", "y"],
            }
        )
        result = fetch_data.tidy_data(table)
        self.assertEqual(list(result.columns), fetch_data.KEEP)
        self.assertEqual(len(result), 1)
        self.assertEqual(result.loc[0, "depth_km"], 3)
        self.assertEqual(result.loc[0, "time"], "1970-01-01 00:00:00")

    def test_save_data_creates_parent_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "nested" / "raw.csv"
            fetch_data.save_data(pd.DataFrame({"value": [1]}), target)
            self.assertEqual(pd.read_csv(target).loc[0, "value"], 1)


class DatabaseProjectTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.conn = sqlite3.connect(":memory:")
        create_user_table(self.conn)

    def tearDown(self):
        self.conn.close()
        self.temp_dir.cleanup()

    def test_registration_login_and_case_insensitive_unique_username(self):
        ok, message = register_user(self.conn, "  Alex ", "long-enough-password")
        self.assertTrue(ok, message)
        self.assertTrue(login_user(self.conn, "alex", "long-enough-password")[0])
        self.assertEqual(
            login_user(self.conn, "Alex", "incorrect-password"),
            login_user(self.conn, "missing", "incorrect-password"),
        )
        self.assertFalse(register_user(self.conn, "ALEX", "long-enough-password")[0])
        self.assertFalse(register_user(self.conn, "new", "short")[0])

    def test_user_crud(self):
        self.conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("alex", "hash"),
        )
        self.conn.commit()
        self.assertEqual(get_user(self.conn, "alex")[1], "alex")
        update_role(self.conn, "alex", "admin")
        self.assertEqual(get_all_users(self.conn)[0][3], "admin")
        delete_user(self.conn, "alex")
        self.assertIsNone(get_user(self.conn, "alex"))

    def test_migrate_users_file_is_idempotent(self):
        user_file = self.root / "users.txt"
        user_file.write_text("alex,$2b$12$examplehash\n", encoding="utf-8")
        self.assertEqual(migrate_users_file(self.conn, user_file), 1)
        self.assertEqual(migrate_users_file(self.conn, user_file), 0)
        self.assertEqual(get_user(self.conn, "alex")[2], "$2b$12$examplehash")

    def test_migrate_users_file_reports_malformed_rows(self):
        user_file = self.root / "users.txt"
        user_file.write_text("malformed\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "line 1"):
            migrate_users_file(self.conn, user_file)

    def test_migrate_legacy_users_file_preserves_source_and_is_idempotent(self):
        user_file = self.root / "USERS_FILE"
        user_file.write_text("alex:b'$2b$12$" + "a" * 53 + "'\n", encoding="utf-8")
        original = user_file.read_text(encoding="utf-8")
        self.assertEqual(migrate_legacy_users_file(self.conn, user_file), 1)
        self.assertEqual(migrate_legacy_users_file(self.conn, user_file), 0)
        self.assertEqual(user_file.read_text(encoding="utf-8"), original)
        self.assertTrue(get_user(self.conn, "alex")[2].startswith("$2b$"))

    def test_csv_and_record_crud(self):
        csv_file = self.root / "raw.csv"
        csv_file.write_text("place,mag\nTown,3.2\nCity,4.5\n", encoding="utf-8")
        self.assertEqual(load_csv(self.conn, csv_file), 2)
        self.assertEqual(count_records(self.conn), 2)
        found = search_records(self.conn, "place", "Town")
        row_id = int(found.loc[0, "row_id"])
        self.assertEqual(update_record(self.conn, row_id, "mag", 5.0), 1)
        self.assertEqual(get_all_records(self.conn).loc[0, "mag"], 5.0)
        add_record(self.conn, {"place": "Village", "mag": 2.1})
        self.assertEqual(count_records(self.conn), 3)
        self.assertEqual(delete_record(self.conn, row_id), 1)
        self.assertEqual(count_records(self.conn), 2)

    def test_record_operations_reject_unknown_column_names(self):
        csv_file = self.root / "raw.csv"
        csv_file.write_text("place,mag\nTown,3.2\n", encoding="utf-8")
        load_csv(self.conn, csv_file)
        with self.assertRaises(ValueError):
            search_records(self.conn, 'mag"; DROP TABLE records;--', "3")


class RecordStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        csv_file = Path(self.temp_dir.name) / "raw.csv"
        csv_file.write_text("place,mag\nTown,3.2\nCity,4.5\n", encoding="utf-8")
        self.store = RecordStore(sqlite3.connect(":memory:"))
        load_csv(self.store.conn, csv_file)

    def tearDown(self):
        self.store.close()
        self.temp_dir.cleanup()

    def test_store_reads_columns_count_and_search(self):
        self.assertEqual(self.store.columns(), ["place", "mag"])
        self.assertEqual(self.store.count(), 2)
        self.assertEqual(len(self.store.search("place", "Cit")), 1)

    def test_store_add_update_and_delete(self):
        self.store.add({"place": "Village", "mag": 2.1})
        self.assertEqual(self.store.count(), 3)
        row_id = int(self.store.search("place", "Village").loc[0, "row_id"])
        self.assertEqual(self.store.update(row_id, "mag", 9.9), 1)
        self.assertEqual(self.store.delete(row_id), 1)
        self.assertEqual(self.store.delete(row_id), 0)
        self.assertEqual(self.store.count(), 2)

    def test_store_rejects_unknown_column_and_empty_add(self):
        with self.assertRaises(ValueError):
            self.store.update(1, "nope", 1)
        with self.assertRaises(ValueError):
            self.store.add({})


if __name__ == "__main__":
    unittest.main()
