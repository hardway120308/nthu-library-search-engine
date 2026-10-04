"""SQLite connection and schema initialization."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from collections.abc import Iterator


class DatabaseConnection:
    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)

    def connect(self):
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def transaction(self):
        @contextmanager
        def managed() -> Iterator[sqlite3.Connection]:
            connection = self.connect()
            try:
                yield connection
                connection.commit()
            except Exception:
                connection.rollback()
                raise
            finally:
                connection.close()
        return managed()

    def initialize_schema(self):
        schema_path = Path(__file__).with_name("schema.sql")
        with self.transaction() as connection:
            connection.executescript(schema_path.read_text(encoding="utf-8"))
