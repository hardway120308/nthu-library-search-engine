"""Small async Playwright browser client."""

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


class WebClient:
    """Own a Playwright browser, context, and page."""

    def __init__(
        self,
        *,
        headless: bool = True,
        timeout: float = 30_000,
        user_agent: str | None = None,
        storage_state_path: str | Path | None = None,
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

    async def start(self) -> Page:
        if self._page is not None:
            return self._page
        if self.storage_state_path is not None and not self.storage_state_path.is_file():
            raise FileNotFoundError(
                f"Storage state file does not exist: {self.storage_state_path}"
            )
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=self.headless)
        self._context = await self._browser.new_context(
            locale="zh-TW",
            user_agent=self.user_agent,
            storage_state=(
                str(self.storage_state_path)
                if self.storage_state_path is not None
                else None
            ),
        )
        self._page = await self._context.new_page()
        self._page.set_default_timeout(self.timeout)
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

    async def save_storage_state(self, path: str | Path) -> None:
        """Save cookies and local storage for reuse in a later browser context."""
        if self._context is None:
            raise RuntimeError("Browser is not started; call start() first")
        state_path = Path(path)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        await self._context.storage_state(path=str(state_path))
        state_path.chmod(0o600)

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
