from database.models import Author, Subject
from scraper.parser import parse_book_details


def test_parse_book_details_handles_live_fields() -> None:
    book = parse_book_details(
        "detail-id",
        {
            "題名": "Ab1 subgroups",
            "作者/創建者": "Lawther, R. (Ross), 1960- ",
            "主題": "Mathematics education -- Numerical mathematics -- Mathematical software",
            "出版者": "Providence, RI : American Mathematical Society",
            "日期": "1999.",
            "識別號": "LC : 99027224",
            "語言": "英文",
        },
    )

    assert book.title == "Ab1 subgroups"
    assert book.authors == (Author("Lawther, R. (Ross), 1960-"),)
    assert book.subjects == (
        Subject("Mathematics education"),
        Subject("Numerical mathematics"),
        Subject("Mathematical software"),
    )
    assert book.publish_year == 1999
    assert book.isbn == "unknown:detail-id"


def test_parse_book_details_extracts_isbn() -> None:
    book = parse_book_details(
        "isbn-id",
        {"識別號": "LC : 99027224\nISBN : 978-986-123-456-7 (平裝)"},
    )

    assert book.isbn == "9789861234567"


def test_parse_book_details_uses_range_start_year() -> None:
    book = parse_book_details("range-id", {"日期": "1999-2003."})

    assert book.publish_year == 1999


def test_parse_book_details_uses_unknown_metadata_when_fields_are_empty() -> None:
    book = parse_book_details("empty-id", {})

    assert book.title == "empty-id"
    assert book.cover is None
    assert book.authors == (Author("unknown"),)
    assert book.subjects == (Subject("unknown"),)


def test_parse_book_details_preserves_cover_url() -> None:
    cover_url = "https://covers.example.test/book.jpg"

    book = parse_book_details("cover-id", {"Cover": cover_url})

    assert book.cover == cover_url
