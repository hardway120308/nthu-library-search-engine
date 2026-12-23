"""High-level scraper workflows for callers such as the CLI."""

import asyncio
import logging
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from database.connection import DatabaseConnection
from database.repository import BookRepository
from search.tokenizer import Tokenizer
from search.tokenizer.map_loader import MapLoader

from .client import WebClient
from .fetcher import (
    BookDetailFetcher,
    KeywordSearchFetcher,
    SearchListFetcher,
    SearchResult,
)
from .parser import parse_book_details
from .sync import CrawlSynchronizer, SQLiteBookSynchronizer, TextFileSynchronizer

Logger = logging.getLogger(__name__)
DEFAULT_SEARCH_KEYWORD = "*"
DEFAULT_KEYWORD_QUEUE_LIMIT = 1000
DEFAULT_TOKENIZER_VOCABULARY = Path("data/tokenizer/cassotis_tc.txt")


@dataclass(frozen=True)
class CrawlResult:
    """Summary of one search-result crawl."""

    pages_crawled: int
    book_ids_found: int


class _KeywordQueue:
    """Track queued and searched terms while enforcing a pending-item limit."""

    def __init__(
        self,
        seeds: Sequence[str],
        tokenizer: Tokenizer,
        limit: int,
    ) -> None:
        self._tokenizer = tokenizer
        self._limit = limit
        self._pending: deque[str] = deque()
        self._queued_keys: set[str] = set()
        self._searched_keys: set[str] = set()

        for seed in seeds:
            self._add_seed(seed)

    def __bool__(self) -> bool:
        return bool(self._pending)

    def pop(self) -> str:
        """Remove and mark the next keyword as searched."""
        keyword = self._pending.popleft()
        keyword_key = keyword.casefold()
        self._queued_keys.remove(keyword_key)
        self._searched_keys.add(keyword_key)
        return keyword

    def add_from_results(self, results: Sequence[SearchResult]) -> None:
        """Queue unseen tokenizer terms from result titles."""
        for result in results:
            if not result.title:
                continue
            for token in self._tokenizer.tokenize(result.title):
                keyword = token.strip()
                if not keyword:
                    continue
                self._add_derived_keyword(keyword)

    def _add_seed(self, keyword: str) -> None:
        keyword_key = keyword.casefold()
        if keyword_key in self._queued_keys:
            return
        if len(self._pending) >= self._limit:
            raise ValueError("number of seed keywords exceeds the keyword queue limit")
        self._pending.append(keyword)
        self._queued_keys.add(keyword_key)

    def _add_derived_keyword(self, keyword: str) -> None:
        keyword_key = keyword.casefold()
        if keyword_key in self._queued_keys or keyword_key in self._searched_keys:
            return
        if len(self._pending) >= self._limit:
            Logger.info(
                "Skipping derived keyword %r: pending queue reached limit %d.",
                keyword,
                self._limit,
            )
            return

        self._pending.append(keyword)
        self._queued_keys.add(keyword_key)
        Logger.info("Added crawl keyword %r to the pending queue.", keyword)


async def crawl_book_ids(
    output_path: str | Path,
    *,
    keywords: Sequence[str] | None = None,
    auto_keywords: bool = False,
    keyword_queue_limit: int = DEFAULT_KEYWORD_QUEUE_LIMIT,
    tokenizer_vocabulary: str | Path = DEFAULT_TOKENIZER_VOCABULARY,
    client_factory: Callable[[], WebClient] = WebClient,
    synchronizer: CrawlSynchronizer | None = None,
) -> CrawlResult:
    """Fetch search-result book IDs and persist them to a text file.

    A client factory and synchronizer can be injected by tests or other
    applications. The default implementation creates and closes a
    :class:`WebClient` and uses :class:`TextFileSynchronizer`.
    """
    search_keywords = _normalise_keywords(keywords)
    if auto_keywords and keywords is None:
        raise ValueError("auto keyword mode requires at least one seed keyword")
    if auto_keywords and keyword_queue_limit < 1:
        raise ValueError("keyword queue limit must be at least 1")

    tokenizer: Tokenizer | None = None
    keyword_queue: _KeywordQueue | None = None
    if auto_keywords:
        vocabulary = MapLoader(tokenizer_vocabulary)
        tokenizer = Tokenizer(vocabulary.mp, vocabulary.max_length)
        keyword_queue = _KeywordQueue(
            search_keywords,
            tokenizer,
            keyword_queue_limit,
        )

    client = client_factory()
    book_id_synchronizer = synchronizer or TextFileSynchronizer(output_path)
    unique_book_ids: set[str] = set()
    pages_crawled = 0

    try:
        fetcher = SearchListFetcher(client)
        if auto_keywords:
            assert keyword_queue is not None
            while keyword_queue:
                keyword = keyword_queue.pop()
                pages_crawled += await _crawl_keyword(
                    fetcher,
                    keyword,
                    book_id_synchronizer,
                    unique_book_ids,
                    on_results=keyword_queue.add_from_results,
                )
        else:
            for keyword in search_keywords:
                pages_crawled += await _crawl_keyword(
                    fetcher,
                    keyword,
                    book_id_synchronizer,
                    unique_book_ids,
                )
    finally:
        await _close_client_gracefully(client)

    return CrawlResult(
        pages_crawled=pages_crawled,
        book_ids_found=len(unique_book_ids),
    )


async def _crawl_keyword(
    fetcher: KeywordSearchFetcher,
    keyword: str,
    synchronizer: CrawlSynchronizer,
    unique_book_ids: set[str],
    *,
    on_results: Callable[[Sequence[SearchResult]], None] | None = None,
) -> int:
    """Fetch every result page for a keyword and persist its book IDs."""
    try:
        await fetcher.visit(keyword)
    except (PlaywrightError, TimeoutError, ValueError) as error:
        Logger.warning(
            "Could not open keyword %r (%s); continuing with the next keyword.",
            keyword,
            error,
        )
        return 0

    page_number = 1
    pages_crawled = 0

    while True:
        try:
            results = await fetcher.get_results()
        except (PlaywrightError, TimeoutError, ValueError) as error:
            Logger.warning(
                "Could not read keyword %r page %d (%s); trying the next page.",
                keyword,
                page_number,
                error,
            )
            try:
                has_next_page = await fetcher.next_page()
            except (PlaywrightError, TimeoutError, ValueError) as next_error:
                Logger.warning(
                    "Could not advance past keyword %r page %d (%s); "
                    "continuing with the next keyword.",
                    keyword,
                    page_number,
                    next_error,
                )
                break
            if not has_next_page:
                Logger.warning(
                    "No next page after failed keyword %r page %d; "
                    "continuing with the next keyword.",
                    keyword,
                    page_number,
                )
                break
            page_number += 1
            continue

        if not results:
            Logger.info(
                "No book IDs found for keyword %r on page %d; stopping.",
                keyword,
                page_number,
            )
            break

        source_ids = [result.source_id for result in results]
        synchronizer.sync(source_ids)
        unique_book_ids.update(source_ids)
        if on_results is not None:
            on_results(results)
        pages_crawled += 1
        Logger.info(
            "Fetched keyword %r page %d: %d book ID(s), %d unique total.",
            keyword,
            page_number,
            len(results),
            len(unique_book_ids),
        )

        try:
            has_next_page = await fetcher.next_page()
        except (PlaywrightError, TimeoutError, ValueError) as error:
            Logger.warning(
                "Could not advance past keyword %r page %d (%s); "
                "continuing with the next keyword.",
                keyword,
                page_number,
                error,
            )
            break
        if not has_next_page:
            Logger.info(
                "Could not click the next page for keyword %r; stopping.",
                keyword,
            )
            break
        page_number += 1

    return pages_crawled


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
                    Logger.warning(
                        "Skipping book %s: detail page returned no data.", source_id
                    )
                    continue
                book = parse_book_details(source_id, details)
            except (
                PlaywrightError,
                PlaywrightTimeoutError,
                TimeoutError,
                ValueError,
            ) as error:
                Logger.warning(
                    "Skipping book %s: unable to fetch details (%s)", source_id, error
                )
                continue

            if not book_synchronizer.sync(book):
                Logger.warning(
                    "Skipping book %s: database constraint violation.", source_id
                )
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
