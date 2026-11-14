"""SQLite connection template."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from types import TracebackType


class DatabaseConnection:

    def __init__(self, database_path: str = "src/database/nthulib.db"):
        """
        convert the relative path into absolue path
        and store it
        """
        cur_file_path = Path(__file__)
        project_root_path = cur_file_path.parent.parent.parent
        database_absolute_path = project_root_path / database_path

        self.database_path = database_absolute_path
        self.raw_conn = None

    def __enter__(self) -> sqlite3.Connection:
        """
        context manager for DatabaseConnection,
        create connection and set foreign key and stop autocommit to manage transactions on our own
        """
        self.raw_conn = sqlite3.connect(self.database_path, autocommit= False)
        self.raw_conn.execute("PRAGMA foreign_keys = ON")

        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None
    ):
        """
        context manager for DatabaseConnection,
        close connection when exit
        """

        if self.raw_conn:
            self.raw_conn.close()

    @contextmanager
    def transaction(self) -> sqlite3.Cursor:
        """
        context manager for transaction,
        create cursor and commit when execute normally, rollback when exception occur
        """
        try:
            cursor = self.raw_conn.cursor()
            yield cursor

            self.raw_conn.commit()

        except Exception:
            self.raw_conn.rollback()
            raise

        finally:
            cursor.close()

    def initialize_schema(self):
        """
        execute the command in schema.sql
        """
        cur_file_path = Path(__file__)
        project_root_path = cur_file_path.parent.parent.parent
        schema_path = project_root_path / "src/database/schema.sql"
        with open(schema_path, 'r') as f:
            script = f.read()

        cursor = self.raw_conn.cursor()
        cursor.executescript(script)
        self.raw_conn.commit()

