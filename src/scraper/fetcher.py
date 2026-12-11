import asyncio
import logging
import re
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TypedDict, TypeVar, cast
from urllib.parse import quote, urljoin, urlsplit

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from .client import WebClient

Logger = logging.getLogger(__name__)
ResultT = TypeVar("ResultT")
TIMEOUT_EXCEPTIONS = (PlaywrightTimeoutError, TimeoutError)
SCROLL_POLL_INTERVAL_MS = 1000
SCROLL_STABLE_ROUNDS = 4
COVER_SOURCE_WAIT_TIMEOUT_MS = 5000
BOOK_RECORD_SELECTOR = (
    "#full-view-container [id^='SEARCH_RESULT_RECORDID_'][id$='_FULL_VIEW']"
)
COVER_SOURCE_SELECTOR = (
    "img.main-img[ng-src]:not([ng-src='']), img.main-img[src]:not([src=''])"
)

SCROLL_METRICS_SCRIPT = """() => {
    const root = document.scrollingElement;
    return {
        height: root?.scrollHeight ?? 0,
        resultCount: document.querySelectorAll('a[href*="docid"]').length,
        loading: Array.from(document.querySelectorAll(
            '[aria-busy="true"], [role="progressbar"], [class*="loading"], [class*="spinner"]'
        )).some((element) => {
            const style = window.getComputedStyle(element);
            return style.display !== "none" && style.visibility !== "hidden";
        }),
    };
}"""
SCROLL_VIEWPORT_SCRIPT = """() => {
    const distance = Math.max(window.innerHeight * 0.65, 300);
    window.scrollBy({ top: distance, behavior: "auto" });
}"""
SCROLL_AT_BOTTOM_SCRIPT = """() => {
    const root = document.scrollingElement;
    return root !== null
        && root.scrollTop + window.innerHeight >= root.scrollHeight - 4;
}"""


class ScrollMetrics(TypedDict):
    height: int
    resultCount: int
    loading: bool


class Fetcher(ABC):
    @abstractmethod
    def get_url(self) -> str:
        raise NotImplementedError("Subclasses must implement get_url() method")

    def __init__(
        self,
        client: WebClient,
        *,
        max_retries: int = 3,
        retry_delay: float = 0.5,
        backoff_factor: float = 2.0,
    ) -> None:
        if max_retries < 0:
            raise ValueError("max_retries must be non-negative")
        if retry_delay < 0:
            raise ValueError("retry_delay must be non-negative")
        if backoff_factor < 1:
            raise ValueError("backoff_factor must be at least 1")

        self.client = client
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.backoff_factor = backoff_factor

    async def _run_with_retry(
        self,
        operation: Callable[[], Awaitable[ResultT]],
        *,
        operation_name: str,
    ) -> ResultT:
        """Run an operation again when Playwright reports a timeout."""
        for attempt in range(self.max_retries + 1):
            try:
                return await operation()
            except (PlaywrightError, TimeoutError) as error:
                if not isinstance(error, TIMEOUT_EXCEPTIONS) and (
                    "execution context was destroyed" not in str(error).casefold()
                ):
                    raise
                if attempt == self.max_retries:
                    Logger.error(
                        "Operation '%s' failed after %d attempt(s)",
                        operation_name,
                        attempt + 1,
                    )
                    raise

                delay = self.retry_delay * (self.backoff_factor**attempt)
                Logger.warning(
                    "Operation '%s' failed; retrying attempt %d/%d in %.2f seconds",
                    operation_name,
                    attempt + 2,
                    self.max_retries + 1,
                    delay,
                )

                if delay:
                    await asyncio.sleep(delay)

        raise RuntimeError("Retry loop exited unexpectedly")

    def show_url(self) -> str:
        """Return the current page's URL"""
        return self.client.page.url

    async def _visit(self, url: str) -> None:
        """Visit the given URL"""
        await self.client.goto(url)

    async def _scroll_to_bottom(self) -> None:
        """Scroll to the bottom of the page"""

        async def operation() -> None:
            await self._scroll_to_bottom_once()

        await self._run_with_retry(operation, operation_name="scroll_to_bottom")

    async def _scroll_to_bottom_once(self) -> None:
        page = self.client.page
        stable_rounds = 0

        for _ in range(200):
            previous_metrics = cast(
                ScrollMetrics,
                await page.evaluate(SCROLL_METRICS_SCRIPT),
            )
            await page.evaluate(SCROLL_VIEWPORT_SCRIPT)
            await page.wait_for_timeout(SCROLL_POLL_INTERVAL_MS)

            current_metrics = cast(
                ScrollMetrics,
                await page.evaluate(SCROLL_METRICS_SCRIPT),
            )
            at_bottom = await page.evaluate(SCROLL_AT_BOTTOM_SCRIPT)

            data_grew = (
                current_metrics["height"] > previous_metrics["height"]
                or current_metrics["resultCount"] > previous_metrics["resultCount"]
            )
            if data_grew or not at_bottom or current_metrics["loading"]:
                stable_rounds = 0
            else:
                stable_rounds += 1
                if stable_rounds >= SCROLL_STABLE_ROUNDS:
                    return

        raise TimeoutError("Infinite-scroll page did not reach a stable state")

    async def _wait_for_selector(self, selector: str, timeout: int = 10000) -> None:
        """Wait for the given selector to appear on the page"""

        async def operation() -> None:
            await self._wait_for_selector_once(selector, timeout)

        await self._run_with_retry(
            operation,
            operation_name=f"wait_for_selector({selector!r})",
        )

    async def _wait_for_selector_once(self, selector: str, timeout: int) -> None:
        await self.client.page.wait_for_selector(selector, timeout=timeout)


@dataclass(frozen=True)
class SearchResult:
    """A book found on a search result page."""

    source_id: str
    title: str | None


class KeywordSearchFetcher(ABC):
    """Common interface for paginated searches by keyword."""

    @abstractmethod
    async def visit(self, keyword: str) -> None:
        """Open the first result page for a keyword."""
        raise NotImplementedError

    @abstractmethod
    async def get_results(self) -> list[SearchResult]:
        """Return the books on the current result page."""
        raise NotImplementedError

    @abstractmethod
    async def next_page(self) -> bool:
        """Advance to the next page, if one is available."""
        raise NotImplementedError


class SearchListFetcher(Fetcher, KeywordSearchFetcher):
    """Fetch paginated search results for a keyword."""

    SEARCH_URL = (
        "https://nthu.primo.exlibrisgroup.com/discovery/search?"
        "query=any,contains,{keyword}&tab=Everything&"
        "search_scope=MyInst_and_CI_NoResearch&"
        "vid=886UST_NTHU:886UST_NTHU&"
        "mfacet=rtype,include,books,1&"
        "mfacet=lang,include,eng,1&mfacet=lang,include,chi,1&"
        "lang=zh-tw&offset=0"
    )
    DEFAULT_KEYWORD = "*"

    def __init__(
        self,
        client: WebClient,
        *,
        max_retries: int = 4,
        retry_delay: float = 0.5,
        backoff_factor: float = 2.0,
    ) -> None:
        super().__init__(
            client,
            max_retries=max_retries,
            retry_delay=retry_delay,
            backoff_factor=backoff_factor,
        )

    @classmethod
    def build_url(cls, keyword: str = DEFAULT_KEYWORD) -> str:
        """Build a search URL for one keyword."""
        keyword = keyword.strip()
        if not keyword:
            raise ValueError("keyword must not be empty")
        return cls.SEARCH_URL.format(keyword=quote(keyword, safe=""))

    def get_url(self) -> str:
        """Return the current page's URL."""
        return self.client.page.url

    async def visit(self, keyword: str = DEFAULT_KEYWORD) -> None:
        """Visit the first result page for a keyword."""

        async def operation() -> None:
            await self._visit(self.build_url(keyword))
            await self._scroll_to_bottom()
            await self._change_results_count_per_page_once()

        await self._run_with_retry(operation, operation_name="search.visit")

    async def change_results_count_per_page(self) -> None:
        """Change the number of results displayed per page to 50"""

        async def operation() -> None:
            await self._change_results_count_per_page_once()

        await self._run_with_retry(
            operation,
            operation_name="search.change_results_count_per_page",
        )

    async def _change_results_count_per_page_once(self) -> None:
        # Click the button to change results count
        button_50 = self.client.page.locator("div.bulks-options button").last
        await button_50.click()

    async def next_page(self) -> bool:
        """Go to the next page of search results"""
        try:
            await self._next_page_once()
        except TIMEOUT_EXCEPTIONS:
            Logger.info("Next page button could not be clicked.")
            return False
        return True

    async def _next_page_once(self) -> None:
        button = self.client.page.locator("div.counter-next > a").first
        await button.click()
        await self._scroll_to_bottom()

    async def get_results(self) -> list[SearchResult]:
        """Get book IDs and titles from the current search result page."""

        async def operation() -> list[SearchResult]:
            await self._wait_for_selector_once("div#searchResultsContainer", 10000)
            link_elements = await self.client.page.locator(
                'h3.item-title a[href*="docid="]'
            ).all()
            results: dict[str, str | None] = {}
            for link in link_elements:
                href = await link.get_attribute("href")
                if not href:
                    continue
                match = re.search(r"docid=([^&]+)", href)
                if not match:
                    Logger.error("Could not find docid in href: %s", href)
                    raise ValueError(f"Could not find docid in href: {href}")
                source_id = match.group(1)
                if "alma" not in source_id.strip().casefold():
                    continue

                title = (await link.inner_text()).strip()
                if not title:
                    title = (await link.get_attribute("title") or "").strip()
                existing_title = results.get(source_id)
                if source_id not in results or (not existing_title and title):
                    results[source_id] = title or None
            return [
                SearchResult(source_id=source_id, title=title)
                for source_id, title in results.items()
            ]

        return await self._run_with_retry(
            operation, operation_name="search.get_results"
        )


class BookDetailFetcher(Fetcher):
    """Fetch given page and handle with parsing logics"""

    URL = (
        "https://nthu.primo.exlibrisgroup.com/discovery/fulldisplay?docid={book_id}&context=L&vid=886UST_NTHU:886UST_NTHU&lang=zh-tw"
        "&search_scope=MyInst_and_CI_NoResearch&adaptor=Local%20Search%20Engine&tab=Everything&query=any,contains,*&offset=0"
    )

    @property
    def book_id(self) -> str:
        """Return the book ID"""
        return self._book_id

    def __init__(
        self,
        client: WebClient,
        book_id: str,
        *,
        max_retries: int = 4,
        retry_delay: float = 0.5,
        backoff_factor: float = 2.0,
    ) -> None:
        super().__init__(
            client,
            max_retries=max_retries,
            retry_delay=retry_delay,
            backoff_factor=backoff_factor,
        )
        self._book_id = book_id

    def get_url(self) -> str:
        """Return the current page's URL"""
        return self.URL.format(book_id=self.book_id)

    async def visit(self) -> None:
        """Visit the book detail page"""

        async def operation() -> None:
            await self._visit(self.get_url())
            await self._wait_for_selector_once("#item-details > div > div", 10000)
            await self._wait_for_cover_source_once()

        await self._run_with_retry(operation, operation_name="book_detail.visit")

    async def get_details(self) -> dict[str, str]:
        """Get the book's details from the current page"""

        async def operation() -> tuple[dict[str, str], str | None]:
            details: dict[str, str] = {}
            detail_elements = await self.client.page.locator(
                "#item-details > div > div"
            ).all()
            for detail in detail_elements:
                text = (await detail.inner_text()).split("\n")
                Logger.warning(text)
                details[text[0].strip()] = "\n".join(line.strip() for line in text[1:])

            cover_url = await self._get_cover_url_once()
            if cover_url is not None:
                details["Cover"] = cover_url
            return details, cover_url

        details, cover_url = await self._run_with_retry(
            operation, operation_name="book_detail.get_details"
        )
        if cover_url is None:
            Logger.info("No cover image found for book %s.", self.book_id)
        else:
            Logger.info("Found cover URL for book %s: %s", self.book_id, cover_url)
        return details

    async def _get_cover_url_once(self) -> str | None:
        """Return the primary record's cover URL, excluding Primo's placeholder."""
        record = self.client.page.locator(BOOK_RECORD_SELECTOR).first
        if await record.count() == 0:
            raise ValueError("Could not find the primary full-view record")

        expected_record_id = f"SEARCH_RESULT_RECORDID_{self.book_id}_FULL_VIEW"
        actual_record_id = await record.get_attribute("id")
        if actual_record_id != expected_record_id:
            raise ValueError(
                f"Expected full-view record {expected_record_id!r}, "
                f"found {actual_record_id!r}"
            )

        image = record.locator("img.main-img").first
        if await image.count() == 0:
            return None

        image_source = await image.get_attribute("ng-src")
        if image_source is None:
            image_source = await image.get_attribute("src")
        if not image_source:
            return None

        image_path = urlsplit(image_source).path
        if image_path.endswith("img/icon_book.png"):
            return None

        return urljoin(self.show_url(), image_source)

    async def _wait_for_cover_source_once(self) -> None:
        """Wait briefly for Primo to populate the primary record's image source."""
        record = self.client.page.locator(BOOK_RECORD_SELECTOR).first
        if await record.count() == 0:
            raise ValueError("Could not find the primary full-view record")

        expected_record_id = f"SEARCH_RESULT_RECORDID_{self.book_id}_FULL_VIEW"
        actual_record_id = await record.get_attribute("id")
        if actual_record_id != expected_record_id:
            raise ValueError(
                f"Expected full-view record {expected_record_id!r}, "
                f"found {actual_record_id!r}"
            )

        cover_source = record.locator(COVER_SOURCE_SELECTOR).first
        try:
            await cover_source.wait_for(
                state="attached",
                timeout=COVER_SOURCE_WAIT_TIMEOUT_MS,
            )
        except PlaywrightTimeoutError:
            return
