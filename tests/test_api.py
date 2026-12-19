import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from database.connection import DatabaseConnection
from database.models import Book
from database.repository import BookRepository
from search.tokenizer import Tokenizer


@pytest.mark.parametrize("journal_mode", ["DELETE", "WAL"])
def test_search_api_reuses_index_and_refreshes_after_database_changes(
    tmp_path: Path,
    journal_mode: str,
) -> None:
    database_path = tmp_path / "library.db"
    with DatabaseConnection(database_path) as database:
        database.initialize_schema()
    with closing(sqlite3.connect(database_path, autocommit=True)) as connection:
        actual_journal_mode = connection.execute(
            f"PRAGMA journal_mode = {journal_mode}"
        ).fetchone()[0]
        assert actual_journal_mode.lower() == journal_mode.lower()

    repository = BookRepository(DatabaseConnection(database_path))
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
    app = create_app(database_path, Tokenizer(set(), max_length=1))

    with TestClient(app) as client:
        initial_response = client.get("/api/search", params={"keyword": "before"})
        assert initial_response.status_code == 200
        assert [book["source_id"] for book in initial_response.json()] == ["book-1"]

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

        refreshed_response = client.get("/api/search", params={"keyword": "after"})
        assert refreshed_response.status_code == 200
        assert [book["source_id"] for book in refreshed_response.json()] == ["book-1"]
