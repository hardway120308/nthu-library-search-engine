"""SQLite repository template for books and crawl runs."""


# TODO: import sqlite3
# TODO: from datetime import datetime, timezone
# TODO: from database.connection import DatabaseConnection


class BookRepository:
    # TODO: 保存 DatabaseConnection 或既有 SQLite connection。

    def __init__(self, database):
        # TODO: 注入 database dependency。
        raise NotImplementedError

    def upsert_book(self, book):
        # TODO: 依 source_id 新增或更新書目。
        # TODO: 使用 raw_hash 避免不必要的更新。
        raise NotImplementedError

    def find_by_source_id(self, source_id):
        # TODO: 依圖書館來源 ID 查詢書目。
        raise NotImplementedError

    def create_crawl_run(self):
        # TODO: 建立 running 狀態的同步紀錄。
        raise NotImplementedError

    def finish_crawl_run(self, run_id, statistics):
        # TODO: 儲存同步結束時間、統計與最終狀態。
        raise NotImplementedError

    def get_statistics(self):
        # TODO: 回傳書目總數、啟用數與最近同步資訊。
        raise NotImplementedError
