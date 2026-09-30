"""Book search service template."""


# TODO: import sqlite3
# TODO: from database.repository import BookRepository


class BookSearchService:
    # TODO: 保存 BookRepository 或 SQLite search connection。

    def __init__(self, repository):
        # TODO: 注入書目 repository。
        raise NotImplementedError

    def search(self, query, limit, offset):
        # TODO: 搜尋標題、作者、出版社、主題與描述。
        # TODO: 依 bm25 相關性排序並排除停用書目。
        raise NotImplementedError

    def search_by_isbn(self, isbn):
        # TODO: 執行 ISBN 精確搜尋。
        raise NotImplementedError

    def search_by_author(self, author, limit, offset):
        # TODO: 執行作者欄位搜尋與分頁。
        raise NotImplementedError

    def search_by_subject(self, subject, limit, offset):
        # TODO: 執行主題欄位搜尋與分頁。
        raise NotImplementedError
