import sqlite3
from pathlib import Path

import pytest

from database.connection import DatabaseConnection


class DummyError(Exception):
    pass


def test_db_context_manager(tmp_path: Path):
    with DatabaseConnection(tmp_path / "test.db") as conn:
        assert conn.raw_conn is not None

    with pytest.raises(sqlite3.ProgrammingError):
        assert conn.raw_conn is not None
        conn.raw_conn.cursor()

    with pytest.raises(DummyError), DatabaseConnection(tmp_path / "test.db") as conn:
        raise DummyError

    with pytest.raises(sqlite3.ProgrammingError):
        assert conn.raw_conn is not None
        conn.raw_conn.cursor()


def test_transaction_context_manager(tmp_path: Path):
    with DatabaseConnection(tmp_path / "test.db") as conn:
        conn.initialize_schema()
        with conn.transaction() as cursor, pytest.raises(DummyError):
            cursor.execute("INSERT INTO publishers(id, name) VALUES('1', 'test')")
            raise DummyError

        assert conn.raw_conn is not None
        cursor = conn.raw_conn.cursor()
        assert cursor.fetchone() is None
