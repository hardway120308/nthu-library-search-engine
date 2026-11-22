"""High-level scraper workflows for callers such as the CLI."""

import asyncio
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from database.connection import DatabaseConnection
from database.repository import BookRepository

from .client import WebClient
from .fetcher import BookDetailFetcher, SearchListFetcher
from .parser import parse_book_details
from .sync import CrawlSynchronizer, SQLiteBookSynchronizer, TextFileSynchronizer

Logger = logging.getLogger(__name__)
DEFAULT_SEARCH_KEYWORD = "*"


@dataclass(frozen=True)
class CrawlResult:
    """Summary of one search-result crawl."""

    pages_crawled: int
    book_ids_found: int


async def crawl_book_ids(
    output_path: str | Path,
    *,
    keywords: Sequence[str] | None = None,
    client_factory: Callable[[], WebClient] = WebClient,
    synchronizer: CrawlSynchronizer | None = None,
) -> CrawlResult:
    """Fetch search-result book IDs and persist them to a text file.

    A client factory and synchronizer can be injected by tests or other
    applications. The default implementation creates and closes a
    :class:`WebClient` and uses :class:`TextFileSynchronizer`.
    """
    client = client_factory()
    book_id_synchronizer = synchronizer or TextFileSynchronizer(output_path)
    search_keywords = _normalise_keywords(keywords)
    unique_book_ids: set[str] = set()
    pages_crawled = 0

    try:
        fetcher = SearchListFetcher(client)
        for keyword in search_keywords:
            if keywords is None:
                await fetcher.visit()
            else:
                await fetcher.visit(keyword)
            page_number = 1
            while True:
                results = await fetcher.get_results()
                if not results:
                    Logger.info(
                        "No book IDs found for keyword %r on page %d; stopping.",
                        keyword,
                        page_number + 1,
                    )
                    break
                book_id_synchronizer.sync(results)
                unique_book_ids.update(results)
                pages_crawled += 1
                Logger.info(
                    "Fetched keyword %r page %d: %d book ID(s), %d unique total.",
                    keyword,
                    page_number,
                    len(results),
                    len(unique_book_ids),
                )
                page_number += 1

                if not await fetcher.next_page():
                    Logger.info(
                        "Could not click the next page for keyword %r; stopping.",
                        keyword,
                    )
                    break
    finally:
        await _close_client_gracefully(client)

    return CrawlResult(
        pages_crawled=pages_crawled,
        book_ids_found=len(unique_book_ids),
    )


async def update_book_details(
    database_path: str | Path,
    *,
    client_factory: Callable[[], WebClient] = WebClient,
    synchronizer: SQLiteBookSynchronizer | None = None,
) -> int:
    """Fetch and persist details for every temporary book in SQLite."""
    database = DatabaseConnection(database_path)
    with database:
        database.initialize_schema()
        source_ids = BookRepository(database).find_source_ids_needing_details()

    if not source_ids:
        Logger.info("No temporary book records require detail updates.")
        return 0

    book_synchronizer = synchronizer or SQLiteBookSynchronizer(database_path)
    client = client_factory()
    updated = 0
    try:
        for source_id in source_ids:
            try:
                fetcher = BookDetailFetcher(client, source_id)
                await fetcher.visit()
                details = await fetcher.get_details()
                if not details:
                    Logger.warning("Skipping book %s: detail page returned no data.", source_id)
                    continue
                book = parse_book_details(source_id, details)
            except (PlaywrightError, PlaywrightTimeoutError, TimeoutError, ValueError) as error:
                Logger.warning("Skipping book %s: unable to fetch details (%s)", source_id, error)
                continue

            if not book_synchronizer.sync(book):
                Logger.warning("Skipping book %s: database constraint violation.", source_id)
                continue
            updated += 1
            Logger.info("Updated book details for %s.", source_id)
    finally:
        await _close_client_gracefully(client)
    return updated


def _normalise_keywords(keywords: Sequence[str] | None) -> tuple[str, ...]:
    """Validate and de-duplicate keywords while preserving their order."""
    if keywords is None:
        return (DEFAULT_SEARCH_KEYWORD,)

    normalised: list[str] = []
    seen: set[str] = set()
    for keyword in keywords:
        stripped = keyword.strip()
        if not stripped:
            raise ValueError("keywords must not contain empty values")
        if stripped not in seen:
            normalised.append(stripped)
            seen.add(stripped)
    if not normalised:
        raise ValueError("at least one keyword is required")
    return tuple(normalised)


async def _close_client_gracefully(client: WebClient) -> None:
    """Finish browser cleanup even when the crawl task is cancelled."""
    close_task = asyncio.create_task(client.close())
    try:
        await asyncio.shield(close_task)
    except asyncio.CancelledError:
        await close_task
        raise
