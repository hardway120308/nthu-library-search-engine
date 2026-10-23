"""Persistence interfaces for data returned by scraper fetchers."""

from abc import ABC, abstractmethod
from collections.abc import Iterable
from pathlib import Path


def _unique_book_ids(book_ids: Iterable[str]) -> list[str]:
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
    """Reserved for persisting book IDs in SQLite."""

    def sync(self, book_ids: Iterable[str]) -> None:
        _unique_book_ids(book_ids)
        raise NotImplementedError("SQLite synchronization is not implemented")
