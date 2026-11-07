"""SQLite repository template for books and crawl runs."""


import sqlite3

# TODO: from datetime import datetime, timezone
from dataclasses import dataclass

from database.connection import DatabaseConnection


@dataclass
class Book:
    source_id: str
    title: str
    cover: str
    publish_year: int
    summary: str
    language: str
    isbn: str
    publishers: tuple[str]
    authors: tuple[str]
    subjects: tuple[str]

class BookRepository:

    def __init__(self, database: DatabaseConnection):
        self.db = database

    def upsert_book(self, new_book: Book):
        # TODO: 依 source_id 新增或更新書目。
        with self.db as conn:
            with conn.transaction() as cur:
                query = """
                INSERT INTO authors(name) VALUES(?)
                """
                cur.execute(query, )


    def find_by_source_id(self, source_id: str):
        with self.db as conn:
            conn.raw_conn.row_factory = sqlite3.Row
            cur = conn.raw_conn.cursor()

            query = """
            SELECT
            books.source_id,
            books.title,
            books.cover,
            books.publish_year,
            books.summary,
            books.language,
            books.isbn,
            GROUP_CONCAT(publishers.name, ',') AS publishers,
            GROUP_CONCAT(authors.name, ',') AS authors,
            GROUP_CONCAT(subjects.name, ',') AS subjects,
            FROM books
            INNER JOIN publishers ON books.publisher_id = publishers.id
            INNER JOIN book_authors ON books.id = book_authors.book_id
            INNER JOIN authors ON book_authors.author_id = authors.id
            INNER JOIN book_subjects ON books.id = book_subjects.book_id
            INNER JOIN subjects ON book_subjects.subject_id = subjects.id
            WHERE books.source_id = ?
            """
            cur.execute(query, source_id)

            res = cur.fetchone()
            res = dict(res)
            for key in ["publishers", "authors", "subjects"]:
                res[key] = tuple(res[key].split(','))

            return Book(**res)

    def create_crawl_run(self):
        # TODO: 建立 running 狀態的同步紀錄。
        raise NotImplementedError

    def finish_crawl_run(self, run_id, statistics):
        # TODO: 儲存同步結束時間、統計與最終狀態。
        raise NotImplementedError

    def get_statistics(self):
        # TODO: 回傳書目總數、啟用數與最近同步資訊。
        raise NotImplementedError
