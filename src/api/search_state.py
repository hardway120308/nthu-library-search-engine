"""Search service lifecycle and SQLite change detection for the API."""

import sqlite3
from pathlib import Path
from threading import Lock

from database.repository import BookRepository
from search.service import BookSearchService
from search.tokenizer import Tokenizer


class SearchServiceCache:
    """Reuse a search service until another SQLite connection changes the DB."""

    def __init__(
        self,
        repository: BookRepository,
        tokenizer: Tokenizer,
        database_path: str | Path,
    ) -> None:
        self._repository = repository
        self._tokenizer = tokenizer
        self._lock = Lock()
        self._version_connection = sqlite3.connect(
            database_path,
            autocommit=True,
            check_same_thread=False,
        )
        try:
            self._data_version = self._read_data_version()
            self._service = BookSearchService(repository, tokenizer)
        except Exception:
            self._version_connection.close()
            raise

    def get_service(self) -> BookSearchService:
        """Return the cached service, rebuilding it after a committed DB change."""
        with self._lock:
            data_version = self._read_data_version()
            if data_version != self._data_version:
                service = BookSearchService(self._repository, self._tokenizer)
                self._service = service
                self._data_version = data_version
            return self._service

    def close(self) -> None:
        """Close the connection used to observe SQLite data-version changes."""
        with self._lock:
            self._version_connection.close()

    def _read_data_version(self) -> int:
        row = self._version_connection.execute("PRAGMA data_version").fetchone()
        if row is None:
            raise RuntimeError("SQLite did not return a data version")
        return int(row[0])
