"""SQLite connection template."""


import sqlite3
from contextlib import contextmanager
from pathlib import Path
from types import TracebackType

#:TODO from typing import Iterator, Optional


class DatabaseConnection:

    def __init__(self, database_path: str):
        cur_file_path = Path(__file__)
        project_root_path = cur_file_path.parent.parent
        database_absolute_path = project_root_path / database_path

        self.database_path = database_absolute_path
        self.raw_conn = None

    def __enter__(self):
        # do I need to change busy timeout?
        self.raw_conn = sqlite3.connect(self.database_path, timeout= 3)
        self.raw_conn.execute("PRAGMA foreign_keys = ON")

        yield self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None
    ):

        if self.raw_conn:
            self.raw_conn.close()

    @contextmanager
    def transaction(self):
        # TODO: 提供 transaction context manager。
        # TODO: 成功時 commit，例外時 rollback。
        raise NotImplementedError

    def initialize_schema(self):
        with open("schema.sql", 'r') as f:
            script = f.read()

        cursor = self.raw_conn.cursor()
        cursor.executescript(script)
