from pathlib import Path
from typing import TypedDict

from database.connection import DatabaseConnection
from database.models import Author, Publisher, Subject
from database.repository import Book, BookRepository


class BookInfo(TypedDict):
    source_id: str
    title: str
    cover: str | None
    publish_year: int
    summary: str
    language: str
    isbn: str
    publisher: Publisher | str
    authors: tuple[Author | str, ...]
    subjects: tuple[Subject | str, ...]


def test_upsert_book_and_find_by_source_id(tmp_path: Path):
    with DatabaseConnection(tmp_path / "test.db") as db:
        db.initialize_schema()

    repo = BookRepository(db)

    info1: BookInfo = {
        "source_id": "id1",
        "title": "title1",
        "cover": "cover1",
        "publish_year": 1,
        "summary": "summary1",
        "language": "language1",
        "isbn": "isbn1",
        "publisher": "publisher1",
        "authors": ("author1", "author2"),
        "subjects": ("subjects1",),
    }
    b1 = Book(**info1)

    repo.upsert_book(b1)
    info1["authors"] = ("author1", "author3")
    b1 = Book(**info1)
    repo.upsert_book(b1)

    res = repo.find_book_by_source_id("id1")
    assert res.authors == ("author1", "author3")


def test_upsert_accepts_nested_book_metadata(tmp_path: Path):
    with DatabaseConnection(tmp_path / "test.db") as db:
        db.initialize_schema()

    repo = BookRepository(db)
    book = Book(
        source_id="nested-id",
        title="Nested title",
        cover=None,
        publish_year=2026,
        summary="Summary",
        language="zh-TW",
        isbn="nested-isbn",
        publisher=Publisher("Nested publisher"),
        authors=(Author("Nested author"),),
        subjects=(Subject("Nested subject"),),
    )

    repo.upsert(book)
    result = repo.find_book_by_source_id("nested-id")

    assert result.publisher == Publisher("Nested publisher")
    assert result.authors == (Author("Nested author"),)
    assert result.subjects == (Subject("Nested subject"),)


def test_upsert_accepts_multiple_books_without_covers(tmp_path: Path):
    with DatabaseConnection(tmp_path / "test.db") as db:
        db.initialize_schema()

    repo = BookRepository(db)
    for source_id in ("no-cover-1", "no-cover-2"):
        assert repo.upsert(
            Book(
                source_id=source_id,
                title=source_id,
                cover=None,
                publish_year=2026,
                summary="",
                language="unknown",
                isbn=f"isbn-{source_id}",
                publisher="Publisher",
                authors=("Author",),
                subjects=("Subject",),
            )
        )

    assert repo.find_book_by_source_id("no-cover-1").cover is None
    assert repo.find_book_by_source_id("no-cover-2").cover is None


def test_upsert_skips_book_when_constraint_is_violated(tmp_path: Path):
    with DatabaseConnection(tmp_path / "test.db") as db:
        db.initialize_schema()

    repo = BookRepository(db)
    existing = Book(
        source_id="existing-id",
        title="Existing title",
        cover=None,
        publish_year=2026,
        summary="Summary",
        language="zh-TW",
        isbn="duplicate-isbn",
        publisher="Existing publisher",
        authors=("Existing author",),
        subjects=("Existing subject",),
    )
    repo.upsert(existing)

    duplicate = Book(
        source_id="duplicate-id",
        title="Duplicate title",
        cover=None,
        publish_year=2026,
        summary="Summary",
        language="zh-TW",
        isbn="duplicate-isbn",
        publisher="Duplicate publisher",
        authors=("Duplicate author",),
        subjects=("Duplicate subject",),
    )

    assert repo.upsert(duplicate) is False
    with DatabaseConnection(tmp_path / "test.db") as database:
        assert database.raw_conn is not None
        assert database.raw_conn.execute(
            "SELECT COUNT(*) FROM books WHERE source_id = ?",
            ("duplicate-id",),
        ).fetchone() == (0,)
        assert database.raw_conn.execute(
            "SELECT COUNT(*) FROM authors WHERE name = ?",
            ("Duplicate author",),
        ).fetchone() == (0,)
