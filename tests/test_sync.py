from pathlib import Path

import pytest

from database.connection import DatabaseConnection
from database.models import Book
from scraper.sync import (
    CrawlSynchronizer,
    SQLiteBookSynchronizer,
    SQLiteSynchronizer,
    TextFileSynchronizer,
)


def test_text_file_synchronizer_persists_unique_book_ids(tmp_path: Path) -> None:
    file_path = tmp_path / "nested" / "book_ids.txt"
    synchronizer = TextFileSynchronizer(file_path)

    synchronizer.sync([" book-1 ", "book-2", "book-1"])
    synchronizer.sync(["book-2", "book-3"])

    assert file_path.read_text(encoding="utf-8") == "book-1\nbook-2\nbook-3\n"


def test_text_file_synchronizer_does_not_create_file_for_empty_results(
    tmp_path: Path,
) -> None:
    file_path = tmp_path / "book_ids.txt"

    TextFileSynchronizer(file_path).sync([])

    assert not file_path.exists()


@pytest.mark.parametrize("book_ids", [[""], ["book-1", 1]])
def test_text_file_synchronizer_rejects_invalid_book_ids(
    tmp_path: Path,
    book_ids: list[object],
) -> None:
    with pytest.raises((TypeError, ValueError)):
        TextFileSynchronizer(tmp_path / "book_ids.txt").sync(book_ids)  # type: ignore[arg-type]


def test_synchronizers_share_common_interface() -> None:
    assert issubclass(TextFileSynchronizer, CrawlSynchronizer)
    assert issubclass(SQLiteSynchronizer, CrawlSynchronizer)


def test_sqlite_synchronizer_persists_unique_temporary_books(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "books.db"
    synchronizer = SQLiteSynchronizer(database_path)

    synchronizer.sync([" book-1 ", "book-2", "book-1"])
    synchronizer.sync(["book-2", "book-3"])

    with DatabaseConnection(database_path) as database:
        assert database.raw_conn is not None
        rows = database.raw_conn.execute(
            "SELECT source_id, title FROM books ORDER BY source_id"
        ).fetchall()

    assert rows == [
        ("book-1", "暫存書籍"),
        ("book-2", "暫存書籍"),
        ("book-3", "暫存書籍"),
    ]


def test_sqlite_book_synchronizer_updates_book_details(tmp_path: Path) -> None:
    database_path = tmp_path / "books.db"
    SQLiteSynchronizer(database_path).sync(["book-1"])

    SQLiteBookSynchronizer(database_path).sync(
        Book(
            source_id="book-1",
            title="Updated title",
            cover=None,
            publish_year=2026,
            summary="",
            language="unknown",
            isbn="isbn-1",
            publisher="Publisher",
            authors=("Author",),
            subjects=("unknown",),
        )
    )

    with DatabaseConnection(database_path) as database:
        assert database.raw_conn is not None
        row = database.raw_conn.execute(
            "SELECT title, isbn FROM books WHERE source_id = ?",
            ("book-1",),
        ).fetchone()
        authors = database.raw_conn.execute(
            """
            SELECT authors.name
            FROM book_authors
            JOIN authors ON authors.id = book_authors.author_id
            JOIN books ON books.id = book_authors.book_id
            WHERE books.source_id = ?
            """,
            ("book-1",),
        ).fetchall()

    assert row == ("Updated title", "isbn-1")
    assert authors == [("Author",)]
