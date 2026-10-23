"""High-level scraper workflows for callers such as the CLI."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .client import DEFAULT_AUTH_STATE_PATH, WebClient
from .fetcher import SearchListFetcher
from .sync import CrawlSynchronizer, TextFileSynchronizer


@dataclass(frozen=True)
class CrawlResult:
    """Summary of one search-result crawl."""

    pages_crawled: int
    book_ids_found: int


async def crawl_book_ids(
    output_path: str | Path,
    *,
    max_pages: int = 1,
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
    if max_pages < 1:
        raise ValueError("max_pages must be at least 1")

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
        for page_number in range(max_pages):
            results = await fetcher.get_results()
            book_id_synchronizer.sync(results)
            unique_book_ids.update(results)
            pages_crawled += 1

            if page_number + 1 < max_pages:
                try:
                    await fetcher.next_page()
                except StopIteration:
                    break
    finally:
        await client.close()

    return CrawlResult(
        pages_crawled=pages_crawled,
        book_ids_found=len(unique_book_ids),
    )
