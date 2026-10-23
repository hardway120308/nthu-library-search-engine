import logging
import re
from abc import abstractmethod

from playwright.async_api import TimeoutError

from scraper import WebClient

Logger = logging.getLogger(__name__)


class Fetcher:
    @abstractmethod
    def get_url(self) -> str:
        """抽象方法：子類別必須實作此方法"""
        raise NotImplementedError("Subclasses must implement get_url() method")

    def __init__(self, client: WebClient) -> None:
        self.client = client

    def show_url(self) -> str:
        """Return the current page's URL"""
        return self.client.page.url

    async def _visit(self, url: str) -> None:
        """Visit the given URL"""
        await self.client.goto(url)

    async def _scroll_to_bottom(self) -> None:
        """Scroll to the bottom of the page"""
        await self.client.page.evaluate(
            """() => {
            window.scrollTo(0, document.body.scrollHeight);
        }"""
        )

    async def _wait_for_selector(self, selector: str, timeout: int = 10000) -> None:
        """Wait for the given selector to appear on the page"""
        try:
            await self.client.page.wait_for_selector(selector, timeout=timeout)
        except TimeoutError as _:
            # retry once if timeout occurs
            Logger.warning(
                f"Timeout occurred while waiting for selector '{selector}'. Retrying..."
            )
            await self.client.page.reload()
            await self.client.page.wait_for_selector(selector, timeout=timeout)


class SearchListFetcher(Fetcher):
    """Fetch search results and handle with parsing logics"""

    URL = (
        "https://nthu.primo.exlibrisgroup.com/discovery/search?query=any,contains,1&tab=Everything&search_scope=MyInst_and_CI_NoResearch"
        "&vid=886UST_NTHU:886UST_NTHU&mfacet=rtype,include,books,1&mfacet=lang,include,eng,1&mfacet=lang,include,chi,1&lang=zh-tw&offset=0"
    )

    def __init__(self, client: WebClient) -> None:
        super().__init__(client)

    def get_url(self) -> str:
        """Return the current page's URL"""
        return self.client.page.url if self.client.page else self.URL

    async def visit(self) -> None:
        """Visit the search result page"""
        await super()._visit(self.URL)
        await super()._scroll_to_bottom()
        await self.change_results_count_per_page()

    async def change_results_count_per_page(self) -> None:
        """Change the number of results displayed per page to 50"""
        try:
            # Click the button to change results count
            button_50 = self.client.page.locator("div.bulks-options button").last
            await button_50.click()
        except TimeoutError as _:
            # reload page and retry once if timeout occurs
            Logger.warning(
                "Timeout occurred while trying to change results count. Retrying..."
            )
            await self.client.page.reload()
            button_50 = self.client.page.locator("div.bulks-options button").last
            await button_50.click()
        finally:
            await super()._scroll_to_bottom()

    async def next_page(self) -> None:
        """Go to the next page of search results"""
        try:
            button = self.client.page.locator("div.counter-next > a").first
            await button.click()
        except TimeoutError as _:
            # reload page and retry once if timeout occurs
            Logger.warning(
                "Timeout occurred while trying to go to the next page. Retrying..."
            )
            await self.client.page.reload()
            button = self.client.page.locator("div.counter-next > a").first
            await button.click()
        finally:
            await super()._scroll_to_bottom()

    async def get_results(self) -> list[str]:
        """Get search results from the current page"""
        # wait 10 seconds for the search result container to appear, if not, raise an error
        await super()._wait_for_selector("div#searchResultsContainer")
        # Locate all anchor elements
        link_elements = await self.client.page.locator("a").all()
        results: list[str] = []
        for link in link_elements:
            href = await link.get_attribute("href")
            # just return book detail url
            if href and "fulldisplay" in href:
                # use regex to find docid=xxxxxx in the href
                match = re.search(r"docid=([^&]+)", href)
                if match:
                    results.append(match.group(1))
                else:
                    Logger.error(f"Could not find docid in href: {href}")
                    raise ValueError(f"Could not find docid in href: {href}")
        return results


class BookDetailFetcher(Fetcher):
    """Fetch given page and handle with parsing logics"""

    URL = (
        "https://nthu.primo.exlibrisgroup.com/discovery/fulldisplay?docid={book_id}&context=L&vid=886UST_NTHU:886UST_NTHU&lang=zh-tw"
        "&search_scope=MyInst_and_CI_NoResearch&adaptor=Local%20Search%20Engine&tab=Everything&query=any,contains,1&offset=0"
    )

    @property
    def book_id(self) -> str:
        """Return the book ID"""
        return self._book_id

    def __init__(self, client: WebClient, book_id: str) -> None:
        super().__init__(client)
        self._book_id = book_id

    def get_url(self) -> str:
        """Return the current page's URL"""
        return self.URL.format(book_id=self.book_id)

    async def visit(self) -> None:
        """Visit the book detail page"""
        await super()._visit(self.get_url())
        await super()._wait_for_selector("#item-details > div > div")

    async def get_details(self) -> dict[str, str]:
        """Get the book's details from the current page"""
        details: dict[str, str] = {}
        # Locate all div elements with class "detail"
        detail_elements = await self.client.page.locator(
            "#item-details > div > div"
        ).all()
        for detail in detail_elements:
            text = await detail.inner_text()
            text = text.split("\n")
            Logger.warning(text)
            details[text[0].strip()] = "\n".join([line.strip() for line in text[1:]])
        return details
