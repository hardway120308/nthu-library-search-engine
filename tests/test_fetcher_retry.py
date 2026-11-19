from collections.abc import Awaitable, Callable
from typing import cast

import pytest
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

import scraper.fetcher as fetcher_module
from scraper import WebClient
from scraper.fetcher import BookDetailFetcher, Fetcher, SearchListFetcher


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


def test_search_url_contains_encoded_keyword() -> None:
    url = SearchListFetcher.build_url("機器學習 & AI")

    assert "query=any,contains,%E6%A9%9F%E5%99%A8%E5%AD%B8%E7%BF%92%20%26%20AI" in url
    assert "query=any,contains,1" not in url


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
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient()
    client.page.timeout_calls = 2
    fetcher = DummyFetcher(client, max_retries=2, retry_delay=0)
    prompts: list[str] = []

    async def fake_to_thread(function: object, prompt: str) -> None:
        assert function is input
        prompts.append(prompt)

    monkeypatch.setattr(fetcher_module.asyncio, "to_thread", fake_to_thread)

    await fetcher.wait_for_selector("selector", timeout=100)

    assert client.page.wait_for_selector_calls == 3
    assert len(prompts) == 1


@pytest.mark.asyncio
async def test_retry_raises_timeout_after_max_retries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient()
    client.page.timeout_calls = 2
    fetcher = DummyFetcher(client, max_retries=1, retry_delay=0)

    async def fake_to_thread(function: object, prompt: str) -> None:
        assert function is input

    monkeypatch.setattr(fetcher_module.asyncio, "to_thread", fake_to_thread)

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
