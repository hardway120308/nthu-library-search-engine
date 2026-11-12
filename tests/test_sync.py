from pathlib import Path

import pytest

from database.connection import DatabaseConnection
from scraper.sync import CrawlSynchronizer, SQLiteSynchronizer, TextFileSynchronizer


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
        rows = database.raw_conn.execute(
            "SELECT source_id, title FROM books ORDER BY source_id"
        ).fetchall()

    assert rows == [
        ("book-1", "暫存書籍"),
        ("book-2", "暫存書籍"),
        ("book-3", "暫存書籍"),
    ]
