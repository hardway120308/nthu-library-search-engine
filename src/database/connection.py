"""SQLite connection template."""

import sqlite3
from contextlib import contextmanager
from collections.abc import Generator
from pathlib import Path
from types import TracebackType


class DatabaseConnection:
    def __init__(self, database_path: str | Path):
        """
        convert the relative path into absolue path
        and store it
        """
        cur_file_path = Path(__file__)
        project_root_path = cur_file_path.parent.parent.parent
        database_absolute_path = project_root_path / Path(database_path)

        self.database_path = database_absolute_path
        self.raw_conn: sqlite3.Connection | None = None

    def __enter__(self) -> "DatabaseConnection":
        """
        context manager for DatabaseConnection,
        create connection and set foreign key and stop autocommit to manage transactions on our own
        """
        self.raw_conn = sqlite3.connect(self.database_path, autocommit=False)
        self.raw_conn.execute("PRAGMA foreign_keys = ON")

        return self

    def __exit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: TracebackType | None,
    ) -> None:
        """
        context manager for DatabaseConnection,
        close connection when exit
        """

        if self.raw_conn:
            self.raw_conn.close()

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Cursor, None, None]:
        """
        context manager for transaction,
        create cursor and commit when execute normally, rollback when exception occur
        """
        if self.raw_conn is None:
            raise RuntimeError("Database connection is not open")
        cursor = self.raw_conn.cursor()
        try:
            yield cursor

            self.raw_conn.commit()

        except Exception:
            self.raw_conn.rollback()
            raise

        finally:
            cursor.close()

    def initialize_schema(self) -> None:
        """
        execute the command in schema.sql
        """
        cur_file_path = Path(__file__)
        project_root_path = cur_file_path.parent.parent.parent
        schema_path = project_root_path / "src/database/schema.sql"
        with open(schema_path, "r") as f:
            script = f.read()

        if self.raw_conn is None:
            raise RuntimeError("Database connection is not open")
        cursor = self.raw_conn.cursor()
        cursor.executescript(script)
        self.raw_conn.commit()
