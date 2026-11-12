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

DEFAULT_AUTH_STATE_PATH = Path(".auth/nthu-storage-state.json")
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
        headless: bool = False,
        timeout: float = 30_000,
        user_agent: str | None = None,
        storage_state_path: str | Path | None = DEFAULT_AUTH_STATE_PATH,
    ) -> None:
        self.headless = headless
        self.timeout = timeout
        self.user_agent = user_agent
        self.storage_state_path = (
            Path(storage_state_path) if storage_state_path is not None else None
        )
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
        self._browser = await self._playwright.chromium.launch(headless=self.headless)
        self._context = await self._browser.new_context(
            locale="zh-TW",
            user_agent=self.user_agent,
            storage_state=(
                str(self.storage_state_path)
                if self.storage_state_path is not None
                and self.storage_state_path.is_file()
                else None
            ),
        )
        self._page = await self._context.new_page()
        self._page.set_default_timeout(self.timeout)
        await self._page.goto(LIBRARY_SEARCH_URL, wait_until="domcontentloaded")
        print("請在瀏覽器中確認 NTHU 登入狀態；若需要請完成登入。")
        await asyncio.to_thread(input, "確認可以開始爬蟲後按 Enter...")
        if self.storage_state_path is not None:
            await self.save_storage_state(self.storage_state_path)
        return self._page

    async def goto(self, url: str) -> Page:
        if not url.strip():
            raise ValueError("url must not be empty")
        await self.start()
        await self.page.goto(url, wait_until="domcontentloaded")
        return self.page

    async def login(
        self,
        storage_state_path: str | Path = DEFAULT_AUTH_STATE_PATH,
        *,
        url: str = LIBRARY_SEARCH_URL,
    ) -> Page:
        """Start the visible browser and confirm the library login."""
        self.set_storage_state_path(storage_state_path)
        page = await self.start()
        if page.url != url:
            await page.goto(url, wait_until="domcontentloaded")
        return page

    async def click(self, css_selector: str) -> None:
        if not css_selector.strip():
            raise ValueError("css_selector must not be empty")
        await self.page.locator(css_selector).click()

    async def save_storage_state(self, path: str | Path) -> None:
        """Save cookies and local storage for reuse in a later browser context."""
        if self._context is None:
            raise RuntimeError("Browser is not started; call start() first")
        state_path = Path(path)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        await self._context.storage_state(path=str(state_path))
        state_path.chmod(0o600)

    async def screenshot(self, path: str | Path) -> None:
        """Take a screenshot of the current page."""
        if self._page is None:
            raise RuntimeError("Browser is not started; call start() first")
        screenshot_path = Path(path)
        screenshot_path.parent.mkdir(parents=True, exist_ok=True)
        await self._page.screenshot(path=str(screenshot_path))

    def set_storage_state_path(self, path: str | Path) -> None:
        if self.started:
            raise RuntimeError(
                "storage_state_path must be configured before the client starts"
            )
        self.storage_state_path = Path(path)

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
