from pathlib import Path

from api.search_state import SearchServiceCache
from database.connection import DatabaseConnection
from database.models import Book
from database.repository import BookRepository
from search.service import BookSearchService
from search.tokenizer import Tokenizer


class CountingBookRepository(BookRepository):
    def __init__(self, database: DatabaseConnection) -> None:
        super().__init__(database)
        self.find_all_books_calls = 0

    def find_all_books(self) -> list[Book]:
        self.find_all_books_calls += 1
        return super().find_all_books()


def test_book_search_service_searches_database_books_and_returns_scores(
    tmp_path: Path,
) -> None:
    with DatabaseConnection(tmp_path / "library.db") as database:
        database.initialize_schema()

    repository = CountingBookRepository(database)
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
    assert repository.find_all_books_calls == 1

    assert service.search("database systems", threshold=100.0) == []

    service.search("python")
    assert repository.find_all_books_calls == 1

    service.refresh()
    assert repository.find_all_books_calls == 2


def test_book_search_service_uses_mode_specific_bm25f_field_weights(
    tmp_path: Path,
) -> None:
    with DatabaseConnection(tmp_path / "library.db") as database:
        database.initialize_schema()

    repository = BookRepository(database)
    repository.upsert(
        Book(
            source_id="title-match",
            title="topic",
            cover=None,
            publish_year=2026,
            summary="",
            language="en",
            isbn="isbn-1",
            publisher="press",
            authors=(),
            subjects=("other",),
        )
    )
    repository.upsert(
        Book(
            source_id="subject-match",
            title="other",
            cover=None,
            publish_year=2025,
            summary="",
            language="en",
            isbn="isbn-2",
            publisher="press",
            authors=(),
            subjects=("topic",),
        )
    )

    service = BookSearchService(repository, Tokenizer(set(), max_length=1))

    keyword_results = service.search("topic")
    subject_results = service.search("topic", mode="subject")

    assert keyword_results[0].book.source_id == "title-match"
    assert subject_results[0].book.source_id == "subject-match"


def test_search_service_cache_rebuilds_only_after_database_changes(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "library.db"
    with DatabaseConnection(database_path) as database:
        database.initialize_schema()

    repository = CountingBookRepository(DatabaseConnection(database_path))
    repository.upsert(
        Book(
            source_id="book-1",
            title="before update",
            cover=None,
            publish_year=2026,
            summary="",
            language="en",
            isbn="isbn-1",
            publisher="publisher-1",
            authors=("author-1",),
            subjects=("subject-1",),
        )
    )
    cache = SearchServiceCache(
        repository,
        Tokenizer(set(), max_length=1),
        database_path,
    )
    try:
        service = cache.get_service()
        assert cache.get_service() is service
        assert repository.find_all_books_calls == 1

        repository.upsert(
            Book(
                source_id="book-1",
                title="after update",
                cover=None,
                publish_year=2026,
                summary="",
                language="en",
                isbn="isbn-1",
                publisher="publisher-1",
                authors=("author-1",),
                subjects=("subject-1",),
            )
        )

        refreshed_service = cache.get_service()
        assert refreshed_service is not service
        assert repository.find_all_books_calls == 2
        assert [
            result.book.source_id for result in refreshed_service.search("after")
        ] == ["book-1"]
        assert cache.get_service() is refreshed_service
        assert repository.find_all_books_calls == 2
    finally:
        cache.close()
