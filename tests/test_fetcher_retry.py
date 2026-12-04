from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from typing import cast

import pytest
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from scraper import WebClient
from scraper.fetcher import (
    BookDetailFetcher,
    Fetcher,
    SearchListFetcher,
    SearchResult,
)


class FakePage:
    def __init__(self) -> None:
        self.reload_count = 0
        self.wait_for_selector_calls = 0
        self.timeout_calls = 0

    async def reload(self) -> None:
        self.reload_count += 1

    async def wait_for_selector(self, selector: str, timeout: int) -> None:
        assert selector == "selector"
        assert timeout == 100
        self.wait_for_selector_calls += 1
        if self.wait_for_selector_calls <= self.timeout_calls:
            raise PlaywrightTimeoutError("timed out")


class FakeClient:
    def __init__(self) -> None:
        self.page = FakePage()


class ResultLink:
    def __init__(
        self,
        href: str,
        text: str = "",
        *,
        aria_label: str | None = None,
        title: str | None = None,
        is_title: bool = True,
    ) -> None:
        self.attributes = {
            "href": href,
            "aria-label": aria_label,
            "title": title,
        }
        self.text = text
        self.is_title = is_title

    async def get_attribute(self, name: str) -> str | None:
        return self.attributes[name]

    async def inner_text(self) -> str:
        return self.text


class ResultLinksLocator:
    def __init__(self, links: list[ResultLink]) -> None:
        self.links = links

    async def all(self) -> list[ResultLink]:
        return self.links


class SearchResultsPage(FakePage):
    def __init__(self, links: list[ResultLink]) -> None:
        super().__init__()
        self.links = links

    async def wait_for_selector(self, selector: str, timeout: int) -> None:
        assert selector == "div#searchResultsContainer"
        assert timeout == 10000

    def locator(self, selector: str) -> ResultLinksLocator:
        assert selector == 'h3.item-title a[href*="docid="]'
        return ResultLinksLocator(
            [link for link in self.links if link.is_title]
        )


class ClickFailLocator:
    @property
    def first(self) -> ClickFailLocator:
        return self

    async def click(self) -> None:
        raise PlaywrightTimeoutError("next page is unavailable")


class ClickFailPage(FakePage):
    def locator(self, selector: str) -> ClickFailLocator:
        assert selector == "div.counter-next > a"
        return ClickFailLocator()


class ClickFailClient(FakeClient):
    def __init__(self) -> None:
        super().__init__()
        self.page = ClickFailPage()


class NavigationDuringScrollLocator:
    def __init__(self, page: NavigationDuringScrollPage) -> None:
        self.page = page

    @property
    def first(self) -> NavigationDuringScrollLocator:
        return self

    async def click(self) -> None:
        self.page.click_count += 1


class NavigationDuringScrollPage(FakePage):
    def __init__(self) -> None:
        super().__init__()
        self.evaluate_calls = 0
        self.click_count = 0

    def locator(self, selector: str) -> NavigationDuringScrollLocator:
        assert selector == "div.counter-next > a"
        return NavigationDuringScrollLocator(self)

    async def evaluate(self, expression: str) -> object:
        self.evaluate_calls += 1
        if self.evaluate_calls == 1:
            raise PlaywrightError(
                "Execution context was destroyed, most likely because of a navigation."
            )
        if "window.scrollBy" in expression:
            return None
        if "root.scrollTop +" in expression:
            return True
        return {"height": 100, "resultCount": 0, "loading": False}

    async def wait_for_timeout(self, timeout: int) -> None:
        assert timeout > 0


def test_search_url_contains_encoded_keyword() -> None:
    url = SearchListFetcher.build_url("機器學習 & AI")

    assert "query=any,contains,%E6%A9%9F%E5%99%A8%E5%AD%B8%E7%BF%92%20%26%20AI" in url
    assert "query=any,contains,1" not in url


def test_fetcher_is_abstract() -> None:
    assert inspect.isabstract(Fetcher)


@pytest.mark.asyncio
async def test_search_results_include_titles_and_deduplicate_book_links() -> None:
    client = FakeClient()
    client.page = SearchResultsPage(
        [
            ResultLink(
                "https://example.test?docid=alma1",
                aria_label="圖像 1",
                is_title=False,
            ),
            ResultLink(
                "https://example.test?docid=alma1",
                "清華大學",
            ),
            ResultLink("https://example.test?docid=alma1", "其他標題"),
            ResultLink("https://example.test?docid=alma2", title="第二本書"),
            ResultLink("https://example.test?docid=other-1"),
        ]
    )
    fetcher = SearchListFetcher(cast(WebClient, client))

    results = await fetcher.get_results()

    assert results == [
        SearchResult("alma1", "清華大學"),
        SearchResult("alma2", "第二本書"),
    ]


def test_search_and_detail_fetchers_retry_five_attempts_by_default() -> None:
    client = cast(WebClient, FakeClient())

    assert SearchListFetcher(client).max_retries == 4
    assert BookDetailFetcher(client, "book-1").max_retries == 4


class DummyFetcher(Fetcher):
    def __init__(
        self,
        client: FakeClient,
        *,
        max_retries: int,
        retry_delay: float,
    ) -> None:
        super().__init__(
            cast(WebClient, client),
            max_retries=max_retries,
            retry_delay=retry_delay,
        )

    def get_url(self) -> str:
        return "https://example.test"

    async def wait_for_selector(self, selector: str, timeout: int) -> None:
        await self._wait_for_selector(selector, timeout)

    async def run(self, operation: Callable[[], Awaitable[object]]) -> object:
        return await self._run_with_retry(
            operation,
            operation_name="test",
        )


@pytest.mark.asyncio
async def test_retry_repeats_timeout_until_operation_succeeds(
) -> None:
    client = FakeClient()
    client.page.timeout_calls = 2
    fetcher = DummyFetcher(client, max_retries=2, retry_delay=0)

    await fetcher.wait_for_selector("selector", timeout=100)

    assert client.page.wait_for_selector_calls == 3


@pytest.mark.asyncio
async def test_retry_raises_timeout_after_max_retries(
) -> None:
    client = FakeClient()
    client.page.timeout_calls = 2
    fetcher = DummyFetcher(client, max_retries=1, retry_delay=0)

    with pytest.raises(PlaywrightTimeoutError):
        await fetcher.wait_for_selector("selector", timeout=100)

    assert client.page.wait_for_selector_calls == 2


@pytest.mark.asyncio
async def test_retry_does_not_catch_unrelated_errors() -> None:
    client = FakeClient()
    fetcher = DummyFetcher(client, max_retries=2, retry_delay=0)
    error = ValueError("invalid result")

    async def operation() -> None:
        raise error

    with pytest.raises(ValueError, match="invalid result"):
        await fetcher.run(operation)

    assert client.page.reload_count == 0


@pytest.mark.asyncio
async def test_next_page_returns_false_when_button_cannot_be_clicked() -> None:
    client = cast(WebClient, ClickFailClient())
    fetcher = SearchListFetcher(client)

    assert await fetcher.next_page() is False


@pytest.mark.asyncio
async def test_next_page_retries_scroll_after_navigation_without_clicking_twice() -> None:
    page = NavigationDuringScrollPage()
    client = FakeClient()
    client.page = page
    fetcher = SearchListFetcher(cast(WebClient, client), retry_delay=0)

    assert await fetcher.next_page() is True
    assert page.click_count == 1
    assert page.evaluate_calls > 1
