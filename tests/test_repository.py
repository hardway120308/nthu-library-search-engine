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


def test_book_from_detail_mapping() -> None:
    book = Book.from_details(
        "detail-id",
        {
            "題名": "資料庫系統",
            "作者": "作者甲；作者乙",
            "出版者": "清華出版社",
            "出版日期": "2024",
            "ISBN": "978-1",
            "語言": "中文",
            "主題": "資料庫、資訊系統",
            "摘要": "書籍摘要",
        },
    )

    assert book.title == "資料庫系統"
    assert book.authors == (Author("作者甲"), Author("作者乙"))
    assert book.subjects == (Subject("資料庫"), Subject("資訊系統"))
    assert book.publish_year == 2024


def test_book_from_detail_mapping_accepts_author_aliases() -> None:
    book = Book.from_details(
        "author-alias-id",
        {
            "題名": "測試書籍",
            "Author(s)": "作者甲 / 作者乙",
            "出版社": "清華出版社",
            "ISBN": "978-2",
        },
    )

    assert book.authors == (Author("作者甲"), Author("作者乙"))


def test_book_from_detail_mapping_accepts_live_date_field() -> None:
    book = Book.from_details(
        "date-id",
        {
            "題名": "Ab1 subgroups",
            "日期": "1999.",
        },
    )

    assert book.publish_year == 1999


def test_book_from_detail_mapping_parses_hierarchical_subjects() -> None:
    book = Book.from_details(
        "subject-id",
        {
            "題名": "主題解析測試",
            "主題": "Mathematics education -- Numerical mathematics -- Mathematical software",
        },
    )

    assert book.subjects == (
        Subject("Mathematics education"),
        Subject("Numerical mathematics"),
        Subject("Mathematical software"),
    )


def test_book_from_detail_mapping_uses_start_of_publish_year_range() -> None:
    book = Book.from_details(
        "range-id",
        {
            "題名": "範圍出版年份",
            "日期": "1999-2003.",
        },
    )

    assert book.publish_year == 1999


def test_book_from_detail_mapping_accepts_live_author_creator_label() -> None:
    book = Book.from_details(
        "live-author-id",
        {
            "題名": "資訊工程",
            "作者/創建者": "行政院國家科學委員會編輯委員",
            "出版者": "台北巿 : 行政院國家科學委員會",
            "識別號": "ISBN : (平裝)",
        },
    )

    assert book.authors == (Author("行政院國家科學委員會編輯委員"),)
    assert book.isbn == "unknown:live-author-id"


def test_book_from_detail_mapping_extracts_isbn_from_identifier_label() -> None:
    book = Book.from_details(
        "isbn-id",
        {
            "題名": "測試 ISBN",
            "識別號": "ISBN : 978-986-123-456-7 (平裝)",
        },
    )

    assert book.isbn == "9789861234567"
