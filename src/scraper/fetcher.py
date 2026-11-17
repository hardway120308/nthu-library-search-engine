import asyncio
import logging
import re
from abc import abstractmethod
from collections.abc import Awaitable, Callable
from typing import TypeVar, cast
from urllib.parse import quote

from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from scraper import WebClient

Logger = logging.getLogger(__name__)
ResultT = TypeVar("ResultT")
TIMEOUT_EXCEPTIONS = (PlaywrightTimeoutError, TimeoutError)
SCROLL_POLL_INTERVAL_MS = 1000
SCROLL_STABLE_ROUNDS = 4


class Fetcher:
    @abstractmethod
    def get_url(self) -> str:
        """抽象方法：子類別必須實作此方法"""
        raise NotImplementedError("Subclasses must implement get_url() method")

    def __init__(
        self,
        client: WebClient,
        *,
        max_retries: int = 4,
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
            except TIMEOUT_EXCEPTIONS:
                if attempt == self.max_retries:
                    Logger.error(
                        "Operation '%s' timed out after %d attempt(s)",
                        operation_name,
                        attempt + 1,
                    )
                    raise

                delay = self.retry_delay * (self.backoff_factor**attempt)
                Logger.warning(
                    "Operation '%s' timed out; retrying attempt %d/%d in %.2f seconds",
                    operation_name,
                    attempt + 2,
                    self.max_retries + 1,
                    delay,
                )
                if attempt + 1 == self.max_retries:
                    Logger.warning(
                        "Final retry for '%s' is ready. "
                        "Check or log in through the open browser, then press Enter.",
                        operation_name,
                    )
                    await asyncio.to_thread(
                        input,
                        "請檢查或登入已開啟的瀏覽器，完成後按 Enter 繼續最後一次重試...",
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
                dict[str, int | bool],
                await page.evaluate(
                    """() => {
                        const root = document.scrollingElement;
                        return {
                            height: root?.scrollHeight ?? 0,
                            resultCount: document.querySelectorAll(
                                'a[href*="docid"]'
                            ).length,
                            loading: Array.from(document.querySelectorAll(
                                '[aria-busy="true"], [role="progressbar"], [class*="loading"], [class*="spinner"]'
                            )).some((element) => {
                                const style = window.getComputedStyle(element);
                                return style.display !== "none"
                                    && style.visibility !== "hidden";
                            }),
                        };
                    }"""
                ),
            )
            await page.evaluate(
                """() => {
                    const distance = Math.max(window.innerHeight * 0.65, 300);
                    window.scrollBy({ top: distance, behavior: "auto" });
                }"""
            )
            await page.wait_for_timeout(SCROLL_POLL_INTERVAL_MS)

            current_metrics = cast(
                dict[str, int | bool],
                await page.evaluate(
                    """() => {
                        const root = document.scrollingElement;
                        return {
                            height: root?.scrollHeight ?? 0,
                            resultCount: document.querySelectorAll(
                                'a[href*="docid"]'
                            ).length,
                            loading: Array.from(document.querySelectorAll(
                                '[aria-busy="true"], [role="progressbar"], [class*="loading"], [class*="spinner"]'
                            )).some((element) => {
                                const style = window.getComputedStyle(element);
                                return style.display !== "none"
                                    && style.visibility !== "hidden";
                            }),
                        };
                    }"""
                ),
            )
            at_bottom = await page.evaluate(
                """() => {
                    const root = document.scrollingElement;
                    return root !== null
                        && root.scrollTop + window.innerHeight
                            >= root.scrollHeight - 4;
                }"""
            )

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


class SearchListFetcher(Fetcher):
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
            await self._scroll_to_bottom_once()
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

    async def next_page(self) -> None:
        """Go to the next page of search results"""

        async def operation() -> None:
            await self._next_page_once()

        await self._run_with_retry(operation, operation_name="search.next_page")

    async def has_next_page(self) -> bool:
        """Return whether the search page exposes an actionable next button."""
        button = self.client.page.locator("div.counter-next > a").first
        return await button.count() != 0

    async def _next_page_once(self) -> None:
        button = self.client.page.locator("div.counter-next > a").first
        await button.click()
        await self._scroll_to_bottom_once()

    async def get_results(self) -> list[str]:
        """Get search results from the current page"""

        async def operation() -> list[str]:
            await self._wait_for_selector_once("div#searchResultsContainer", 10000)
            link_elements = await self.client.page.locator("a").all()
            results: list[str] = []
            for link in link_elements:
                href = await link.get_attribute("href")
                if href and "docid" in href:
                    match = re.search(r"docid=([^&]+)", href)
                    if match:
                        results.append(match.group(1))
                    else:
                        Logger.error(f"Could not find docid in href: {href}")
                        raise ValueError(f"Could not find docid in href: {href}")
            return results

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

        await self._run_with_retry(operation, operation_name="book_detail.visit")

    async def get_details(self) -> dict[str, str]:
        """Get the book's details from the current page"""

        async def operation() -> dict[str, str]:
            details: dict[str, str] = {}
            detail_elements = await self.client.page.locator(
                "#item-details > div > div"
            ).all()
            for detail in detail_elements:
                text = (await detail.inner_text()).split("\n")
                Logger.warning(text)
                details[text[0].strip()] = "\n".join(line.strip() for line in text[1:])
            return details

        return await self._run_with_retry(
            operation, operation_name="book_detail.get_details"
        )
