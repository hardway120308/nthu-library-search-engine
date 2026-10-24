"""SQLite connection template."""


import sqlite3
from contextlib import contextmanager
from pathlib import Path

# TODO: from typing import Iterator, Optional


class DatabaseConnection:

    def __init__(self, database_path: str):
        cur_file_path = Path(__file__)
        project_root_path = cur_file_path.parent.parent
        database_absolute_path = project_root_path / database_path

        self.database_path = database_absolute_path

    @contextmanager
    def connect(self) -> sqlite3.Connection:
        # TODO: 建立 SQLite connection。
        # TODO: 啟用 foreign keys 與 busy timeout。
        try:
            primitive_conn = sqlite3.connect(self.database_path, timeout= 3)
            primitive_conn.execute("PRAGMA foreign_keys = ON")

            yield primitive_conn

        finally:
            primitive_conn.close()

    def transaction(self):
        # TODO: 提供 transaction context manager。
        # TODO: 成功時 commit，例外時 rollback。
        raise NotImplementedError

    def initialize_schema(self):
        # TODO: 執行 schema.sql。
        raise NotImplementedError
