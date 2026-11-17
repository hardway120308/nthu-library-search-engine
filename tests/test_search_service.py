from pathlib import Path

from database.connection import DatabaseConnection
from database.models import Book
from database.repository import BookRepository
from search.service import BookSearchService
from search.tokenizer import Tokenizer


def test_book_search_service_searches_database_books_and_returns_scores(
    tmp_path: Path,
) -> None:
    with DatabaseConnection(tmp_path / "library.db") as database:
        database.initialize_schema()

    repository = BookRepository(database)
    repository.upsert(
        Book(
            source_id="book-1",
            title="Python database",
            cover=None,
            publish_year=2026,
            summary="database systems",
            language="en",
            isbn="isbn-1",
            publisher="publisher-1",
            authors=("author-1",),
            subjects=("computer science",),
        )
    )
    repository.upsert(
        Book(
            source_id="book-2",
            title="Database basics",
            cover=None,
            publish_year=2025,
            summary="database",
            language="en",
            isbn="isbn-2",
            publisher="publisher-2",
            authors=("author-2",),
            subjects=("computer science",),
        )
    )
    repository.upsert(
        Book(
            source_id="book-3",
            title="Python programming",
            cover=None,
            publish_year=2024,
            summary="programming",
            language="en",
            isbn="isbn-3",
            publisher="publisher-3",
            authors=("author-3",),
            subjects=("software",),
        )
    )

    tokenizer = Tokenizer(set(), max_length=1)
    service = BookSearchService(repository, tokenizer)

    results = service.search("database systems", limit=1)

    assert len(results) == 1
    assert results[0].book.source_id == "book-1"
    assert results[0].score > 0
