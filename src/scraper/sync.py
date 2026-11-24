"""Persistence interfaces for data returned by scraper fetchers."""

import logging
from abc import ABC, abstractmethod
from collections.abc import Iterable
from pathlib import Path

from database.connection import DatabaseConnection
from database.models import Book
from database.repository import BookRepository

Logger = logging.getLogger(__name__)


def _unique_book_ids(book_ids: Iterable[object]) -> list[str]:
    """Validate and deduplicate book IDs while preserving their order."""
    unique_ids: list[str] = []
    seen: set[str] = set()
    for book_id in book_ids:
        if not isinstance(book_id, str):
            raise TypeError("book_ids must contain only strings")
        book_id = book_id.strip()
        if not book_id:
            raise ValueError("book_ids must not contain empty values")
        if book_id not in seen:
            seen.add(book_id)
            unique_ids.append(book_id)
    return unique_ids


class CrawlSynchronizer(ABC):
    """Persist book IDs returned by a fetcher."""

    @abstractmethod
    def sync(self, book_ids: Iterable[str]) -> None:
        """Persist the supplied book IDs."""
        raise NotImplementedError


class TextFileSynchronizer(CrawlSynchronizer):
    """Append new book IDs to a text file, one ID per line.

    Existing IDs are read before writing so repeated pages or repeated runs do
    not create duplicate entries.
    """

    def __init__(
        self,
        file_path: str | Path,
        *,
        encoding: str = "utf-8",
    ) -> None:
        self.file_path = Path(file_path)
        self.encoding = encoding

    def sync(self, book_ids: Iterable[str]) -> None:
        new_book_ids = _unique_book_ids(book_ids)
        if not new_book_ids:
            return

        existing_ids: set[str] = set()
        if self.file_path.exists():
            with self.file_path.open("r", encoding=self.encoding) as file:
                existing_ids = {line.strip() for line in file if line.strip()}

        ids_to_write = [
            book_id for book_id in new_book_ids if book_id not in existing_ids
        ]
        if not ids_to_write:
            return

        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        with self.file_path.open("a", encoding=self.encoding) as file:
            file.writelines(f"{book_id}\n" for book_id in ids_to_write)


class SQLiteSynchronizer(CrawlSynchronizer):
    """Persist book IDs as temporary book records in SQLite."""

    def __init__(self, database_path: str | Path) -> None:
        self.database = DatabaseConnection(database_path)

    def sync(self, book_ids: Iterable[str]) -> None:
        unique_book_ids = _unique_book_ids(book_ids)
        if not unique_book_ids:
            return

        with self.database as database:
            database.initialize_schema()
        BookRepository(self.database).upsert_book_ids(unique_book_ids)


class SQLiteBookSynchronizer:
    """Persist fully parsed book details in SQLite."""

    def __init__(self, database_path: str | Path) -> None:
        self.database = DatabaseConnection(database_path)

    def sync(self, book: Book) -> bool:
        with self.database as database:
            database.initialize_schema()
        if BookRepository(self.database).upsert(book):
            return True
        else:
            # Remove this book since it has violated the unique constraint on fields
            Logger.warning(
                "Book %s violated constraints. Deleting it.",
                book.source_id,
            )
            BookRepository(self.database).delete_book(book.source_id)
            return False
