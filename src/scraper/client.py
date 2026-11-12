"""Small async Playwright browser client."""

import asyncio
import types
from pathlib import Path
from typing import Self

from playwright.async_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    async_playwright,
)

LIBRARY_SEARCH_URL = (
    "https://nthu.primo.exlibrisgroup.com/discovery/search?"
    "query=any,contains,*&tab=Everything&search_scope=MyInst_and_CI_NoResearch"
    "&vid=886UST_NTHU:886UST_NTHU&lang=zh-tw"
)


class WebClient:
    """Own a Playwright browser, context, and page."""

    def __init__(
        self,
        *,
        timeout: float = 30_000,
        user_agent: str | None = None,
    ) -> None:
        self.timeout = timeout
        self.user_agent = user_agent
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    @property
    def page(self) -> Page:
        if self._page is None:
            raise RuntimeError("Browser is not started; call start() first")
        return self._page

    @property
    def started(self) -> bool:
        return self._page is not None

    async def start(self) -> Page:
        if self._page is not None:
            return self._page
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch()
        self._context = await self._browser.new_context(
            locale="zh-TW",
            user_agent=self.user_agent,
        )
        self._page = await self._context.new_page()
        self._page.set_default_timeout(self.timeout)
        await self._page.goto(LIBRARY_SEARCH_URL, wait_until="domcontentloaded")
        print("請在開啟的瀏覽器中完成 NTHU 登入。")
        await asyncio.to_thread(input, "確認已登入並看到圖書館頁面後按 Enter...")
        return self._page

    async def goto(self, url: str) -> Page:
        if not url.strip():
            raise ValueError("url must not be empty")
        await self.start()
        await self.page.goto(url, wait_until="domcontentloaded")
        return self.page

    async def click(self, css_selector: str) -> None:
        if not css_selector.strip():
            raise ValueError("css_selector must not be empty")
        await self.page.locator(css_selector).click()

    async def screenshot(self, path: str | Path) -> None:
        """Take a screenshot of the current page."""
        if self._page is None:
            raise RuntimeError("Browser is not started; call start() first")
        screenshot_path = Path(path)
        screenshot_path.parent.mkdir(parents=True, exist_ok=True)
        await self._page.screenshot(path=str(screenshot_path))

    async def close(self) -> None:
        if self._context is not None:
            await self._context.close()
        if self._browser is not None:
            await self._browser.close()
        if self._playwright is not None:
            await self._playwright.stop()
        self._page = None
        self._context = None
        self._browser = None
        self._playwright = None

    async def __aenter__(self) -> Self:
        await self.start()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: types.TracebackType | None,
    ) -> None:
        await self.close()
