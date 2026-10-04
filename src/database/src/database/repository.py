"""SQLite repository for normalized book records."""

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from database.connection import DatabaseConnection


class BookRepository:
    def __init__(self, database: DatabaseConnection):
        self.database = database

    def upsert_book(self, book: dict[str, Any]) -> str:
        now = datetime.now(timezone.utc).isoformat()
        with self.database.transaction() as connection:
            existing = connection.execute(
                "SELECT id, raw_hash FROM books WHERE source_id = ?",
                (book["source_id"],),
            ).fetchone()
            if existing and existing["raw_hash"] == book["raw_hash"]:
                return "unchanged"
            if existing:
                book_id = existing["id"]
                connection.execute(
                    """UPDATE books SET title=?, cover_url=?, publish_year=?,
                    description=?, language=?, isbn=?, edition=?, detail_url=?,
                    raw_hash=?, last_seen_at=?, is_active=1 WHERE id=?""",
                    self._book_values(book, now) + (book_id,),
                )
                result = "updated"
            else:
                cursor = connection.execute(
                    """INSERT INTO books
                    (source_id,title,cover_url,publish_year,description,language,
                     isbn,edition,detail_url,raw_hash,first_seen_at,last_seen_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (book["source_id"],) + self._book_values(book, now) + (now,),
                )
                book_id = cursor.lastrowid
                result = "created"
            self._replace_relations(connection, book_id, book)
            return result

    @staticmethod
    def _book_values(book: dict[str, Any], now: str) -> tuple[Any, ...]:
        return (
            book["title"], book.get("cover_url"), book.get("publish_year"),
            book.get("description"), book.get("language"), book.get("isbn"),
            book.get("edition"), book["detail_url"], book["raw_hash"], now,
        )

    def find_by_source_id(self, source_id: str) -> sqlite3.Row | None:
        with self.database.transaction() as connection:
            return connection.execute(
                "SELECT * FROM books WHERE source_id = ?", (source_id,)
            ).fetchone()

    def create_crawl_run(self) -> int:
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO crawl_runs (started_at) VALUES (?)",
                (datetime.now(timezone.utc).isoformat(),),
            )
            return int(cursor.lastrowid)

    def finish_crawl_run(self, run_id: int, statistics: dict[str, Any]) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                """UPDATE crawl_runs SET finished_at=?, status=?, statistics_json=?
                WHERE id=?""",
                (
                    datetime.now(timezone.utc).isoformat(),
                    statistics.get("status", "completed"),
                    json.dumps(statistics, ensure_ascii=False),
                    run_id,
                ),
            )

    def get_statistics(self) -> dict[str, int]:
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total, SUM(is_active) AS active FROM books"
            ).fetchone()
            return {"total": row["total"], "active": row["active"] or 0}

    @staticmethod
    def _replace_relations(
        connection: sqlite3.Connection, book_id: int, book: dict[str, Any]
    ) -> None:
        for table in ("book_authors", "book_publishers", "book_keywords", "book_subjects", "book_availability"):
            connection.execute(f"DELETE FROM {table} WHERE book_id = ?", (book_id,))
        relation_data = (
            ("authors", "authors", "book_authors", "author_id"),
            ("publishers", "publishers", "book_publishers", "publisher_id"),
            ("keywords", "keywords", "book_keywords", "keyword_id"),
            ("subjects", "subjects", "book_subjects", "subject_id"),
        )
        for book_key, entity_table, link_table, entity_key in relation_data:
            for position, name in enumerate(book.get(book_key, [])):
                entity = connection.execute(
                    f"INSERT INTO {entity_table} (name) VALUES (?) "
                    "ON CONFLICT(name) DO UPDATE SET name=excluded.name RETURNING id",
                    (name,),
                ).fetchone()
                connection.execute(
                    f"INSERT INTO {link_table} (book_id, {entity_key}, position) VALUES (?, ?, ?)",
                    (book_id, entity["id"], position),
                )
        for availability in book.get("availability", []):
            text = availability.get("text")
            if text:
                connection.execute(
                    """INSERT INTO book_availability
                    (book_id,location,status,call_number,text) VALUES (?,?,?,?,?)""",
                    (book_id, availability.get("location"), availability.get("status"),
                     availability.get("call_number"), text),
                )
