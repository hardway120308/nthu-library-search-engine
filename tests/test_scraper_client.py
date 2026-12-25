from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from scraper import client as scraper_client


@pytest.mark.asyncio
async def test_web_client_starts_maximized_browser(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    page = Mock()
    page.goto = AsyncMock()
    context = Mock()
    context.new_page = AsyncMock(return_value=page)
    context.close = AsyncMock()
    browser = Mock()
    browser.new_context = AsyncMock(return_value=context)
    browser.close = AsyncMock()
    chromium = Mock()
    chromium.launch = AsyncMock(return_value=browser)
    playwright = SimpleNamespace(chromium=chromium, stop=AsyncMock())
    manager = Mock()
    manager.start = AsyncMock(return_value=playwright)

    monkeypatch.setattr(scraper_client, "async_playwright", lambda: manager)
    monkeypatch.setattr("builtins.input", lambda _prompt: "")

    web_client = scraper_client.WebClient()
    await web_client.start()

    chromium.launch.assert_awaited_once_with(
        headless=False,
        args=["--start-maximized"],
    )
    browser.new_context.assert_awaited_once_with(
        locale="zh-TW",
        user_agent=None,
        viewport=None,
    )
    await web_client.close()
