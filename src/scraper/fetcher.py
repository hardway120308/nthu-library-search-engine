import logging
from abc import abstractmethod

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

    def _visit(self, url: str) -> None:
        """Visit the given URL"""
        return self.client.goto(url)

    def _scroll_to_bottom(self) -> None:
        """Scroll to the bottom of the page"""
        return self.client.page.evaluate(
            """() => {
            window.scrollTo(0, document.body.scrollHeight);
        }"""
        )

    def _wait_for_selector(self, selector: str, timeout: int = 30000) -> None:
        """Wait for the given selector to appear on the page"""
        return self.client.page.wait_for_selector(selector, timeout=timeout)


class SearchListFetcher(Fetcher):
    """Fetch search results and handle with parsing logics"""

    URL = (
        "https://nthu.primo.exlibrisgroup.com/discovery/search?query=any,contains,1&tab=Everything&search_scope=MyInst_and_CI_NoResearch"
        "&vid=886UST_NTHU:886UST_NTHU&mfacet=rtype,include,books,1&mfacet=lang,include,eng,1&mfacet=lang,include,chi,1&lang=zh-tw&offset={offset}"
    )

    @property
    def now_offset(self) -> int:
        """Return the current offset for search results"""
        return self._now_offset

    def __init__(self, client: WebClient) -> None:
        super().__init__(client)
        self._now_offset = -20

    def get_url(self) -> str:
        """Return the current page's URL"""
        return self.URL.format(offset=self.now_offset)

    async def next_page(self) -> None:
        """Go to the next page of search results"""
        self.now_offset += 20
        await super()._visit(self.get_url())
        await super()._scroll_to_bottom()

    async def get_results(self) -> list:
        """Get search results from the current page"""
        # wait 30 seconds for the search result container to appear, if not, raise an error
        await super()._wait_for_selector("div#search-results-container", timeout=30000)
        # Locate all anchor elements
        link_elements = await self.client.page.locator("a").all()
        results = []
        for link in link_elements:
            href = await link.get_attribute("href")
            if "fulldisplay" in href:
                raw_text = await link.inner_text()
                text = raw_text.strip().replace("\n", " ")  # Clean up multiline text
                results.append({"text": text, "url": href})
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
        await super()._wait_for_selector("#item-details > div > div", timeout=30000)

    async def get_details(self) -> dict[str, str]:
        """Get the book's details from the current page"""
        details = {}
        # Locate all div elements with class "detail"
        detail_elements = await self.client.page.locator(
            "#item-details > div > div"
        ).all()
        for detail in detail_elements:
            text = await detail.inner_text()
            text = text.split("\n")
            Logger.warn(text)
            details[text[0].strip()] = "\n".join([line.strip() for line in text[1:]])
        return details
