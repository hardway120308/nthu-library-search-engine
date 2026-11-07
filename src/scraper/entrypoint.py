"""High-level scraper workflows for callers such as the CLI."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
from pathlib import Path

from .client import DEFAULT_AUTH_STATE_PATH, WebClient
from .fetcher import SearchListFetcher
from .sync import CrawlSynchronizer, TextFileSynchronizer

Logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CrawlResult:
    """Summary of one search-result crawl."""

    pages_crawled: int
    book_ids_found: int


async def crawl_book_ids(
    output_path: str | Path,
    *,
    headless: bool = False,
    storage_state_path: str | Path | None = DEFAULT_AUTH_STATE_PATH,
    client_factory: Callable[..., WebClient] = WebClient,
    synchronizer: CrawlSynchronizer | None = None,
) -> CrawlResult:
    """Fetch search-result book IDs and persist them to a text file.

    A client factory and synchronizer can be injected by tests or other
    applications. The default implementation creates and closes a
    :class:`WebClient` and uses :class:`TextFileSynchronizer`.
    """
    client = client_factory(
        headless=headless,
        storage_state_path=storage_state_path,
    )
    book_id_synchronizer = synchronizer or TextFileSynchronizer(output_path)
    unique_book_ids: set[str] = set()
    pages_crawled = 0

    try:
        fetcher = SearchListFetcher(client)
        await fetcher.visit()
        while True:
            results = await fetcher.get_results()
            if not results:
                Logger.info("No book IDs found on page %d; stopping.", pages_crawled + 1)
                break
            book_id_synchronizer.sync(results)
            unique_book_ids.update(results)
            pages_crawled += 1
            Logger.info(
                "Fetched page %d: %d book ID(s), %d unique total.",
                pages_crawled,
                len(results),
                len(unique_book_ids),
            )

            if not await fetcher.has_next_page():
                Logger.info("No next page available; crawl complete.")
                break
            Logger.debug("Moving to page %d.", pages_crawled + 1)
            await fetcher.next_page()
    finally:
        await client.close()

    return CrawlResult(
        pages_crawled=pages_crawled,
        book_ids_found=len(unique_book_ids),
    )
