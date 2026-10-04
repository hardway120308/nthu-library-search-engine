"""Book repository interface."""

from typing import Any

from database.connection import DatabaseConnection


class BookRepository:
    def __init__(self, database: DatabaseConnection):
        raise NotImplementedError

    def upsert_book(self, book: dict[str, Any]) -> str:
        raise NotImplementedError

    def find_by_source_id(self, source_id: str):
        raise NotImplementedError

    def create_crawl_run(self) -> int:
        raise NotImplementedError

    def finish_crawl_run(self, run_id: int, statistics: dict[str, Any]) -> None:
        raise NotImplementedError

    def get_statistics(self) -> dict[str, int]:
        raise NotImplementedError
