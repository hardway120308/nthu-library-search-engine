"""Coordinate scraping, normalization, and database persistence."""

import logging
from collections.abc import Iterator
from typing import Any

from scraper.client import LibraryClient
from scraper.normalizer import BookNormalizer
from scraper.parser import LibraryParser

logger = logging.getLogger(__name__)


class CrawlSynchronizer:
    def __init__(
        self,
        client: LibraryClient,
        parser: LibraryParser,
        normalizer: BookNormalizer,
        repository: Any,
    ) -> None:
        self.client = client
        self.parser = parser
        self.normalizer = normalizer
        self.repository = repository
        self.statistics: dict[str, int] = {
            "records_seen": 0,
            "records_created": 0,
            "records_updated": 0,
            "records_unchanged": 0,
            "records_failed": 0,
        }

    def run(self, max_pages: int) -> dict[str, int]:
        if max_pages < 1:
            raise ValueError("max_pages must be at least 1")

        run_id = self.repository.create_crawl_run()
        try:
            for rendered_page in self.client.iter_book_sources(max_pages):
                for raw_book in self.collect_book_details(rendered_page):
                    self.statistics["records_seen"] += 1
                    try:
                        self.sync_one(raw_book)
                    except Exception as error:
                        self.statistics["records_failed"] += 1
                        self.record_failure(raw_book.get("source_id"), error)
            self.repository.finish_crawl_run(run_id, self.statistics)
        except Exception:
            failure_statistics = {**self.statistics, "status": "failed"}
            self.repository.finish_crawl_run(run_id, failure_statistics)
            raise
        finally:
            self.client.close()
        return dict(self.statistics)

    def sync_one(self, raw_book: dict[str, Any]) -> Any:
        normalized_book = self.normalizer.normalize(raw_book)
        result = self.repository.upsert_book(normalized_book)
        if result in {"created", "inserted"}:
            self.statistics["records_created"] += 1
        elif result in {"unchanged", "skipped"}:
            self.statistics["records_unchanged"] += 1
        else:
            self.statistics["records_updated"] += 1
        return result

    def collect_book_details(
        self, rendered_search_page: Any
    ) -> Iterator[dict[str, Any]]:
        for result in self.parser.parse_search_results(rendered_search_page):
            source_id = result["source_id"]
            try:
                detail_page = self.client.fetch_book_detail(result["detail_url"])
                detail = self.parser.parse_book_detail(
                    detail_page,
                    source_id,
                    result["detail_url"],
                )
                yield {
                    **result,
                    **{key: value for key, value in detail.items() if value not in (None, "", [])},
                }
            except Exception as error:
                self.statistics["records_failed"] += 1
                self.record_failure(source_id, error)

    @staticmethod
    def record_failure(source_id: str | None, error: Exception) -> None:
        logger.warning(
            "Failed to synchronize book source_id=%s: %s",
            source_id or "<unknown>",
            error,
        )
