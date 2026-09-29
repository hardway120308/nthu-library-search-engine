"""SQLite connection template."""


# TODO: import sqlite3
# TODO: from contextlib import contextmanager
# TODO: from pathlib import Path
# TODO: from typing import Iterator, Optional


class DatabaseConnection:
    # TODO: 保存 SQLite database path。

    def __init__(self, database_path):
        # TODO: 保存資料庫路徑並準備連線設定。
        pass

    def connect(self):
        # TODO: 建立 SQLite connection。
        # TODO: 啟用 foreign keys 與 busy timeout。
        pass

    def transaction(self):
        # TODO: 提供 transaction context manager。
        # TODO: 成功時 commit，例外時 rollback。
        pass

    def initialize_schema(self):
        # TODO: 執行 schema.sql。
        pass
