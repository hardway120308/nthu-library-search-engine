"""Selenium client for fetching rendered library search pages."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as expected
from selenium.webdriver.support.ui import WebDriverWait


Locator = tuple[str, str]
DriverFactory = Callable[[Any], WebDriver]


@dataclass(frozen=True)
class ClientSelectors:
    """DOM locations used to detect completed search and detail pages."""

    results: Locator = (
        By.CSS_SELECTOR,
        "[data-search-results], #search-results, .search-results, table",
    )
    result_rows: Locator = (
        By.CSS_SELECTOR,
        "[data-search-result], .search-result, tbody tr",
    )
    detail: Locator = (
        By.CSS_SELECTOR,
        "[data-book-detail], #book-detail, .book-detail, main",
    )
    loading: Locator | None = (
        By.CSS_SELECTOR,
        "[data-loading], .loading, .spinner, .loading-indicator",
    )


class LibraryClient:
    def __init__(
        self,
        base_url: str,
        driver_factory: DriverFactory | None = None,
        *,
        search_url_template: str = "{base_url}?page={page}",
        page_size: int = 10,
        headless: bool = True,
        page_load_timeout: float = 30,
        wait_timeout: float = 15,
        user_agent: str | None = None,
        selectors: ClientSelectors | None = None,
    ) -> None:
        if not base_url.strip():
            raise ValueError("base_url must not be empty")
        if page_load_timeout <= 0 or wait_timeout <= 0:
            raise ValueError("timeouts must be greater than zero")
        if "{page}" not in search_url_template:
            if "{offset}" not in search_url_template:
                raise ValueError(
                    "search_url_template must contain '{page}' or '{offset}'"
                )
        if page_size < 1:
            raise ValueError("page_size must be at least 1")

        self.base_url = base_url.rstrip("/")
        self.search_url_template = search_url_template
        self.page_size = page_size
        self.headless = headless
        self.page_load_timeout = page_load_timeout
        self.wait_timeout = wait_timeout
        self.user_agent = user_agent
        self.selectors = selectors or ClientSelectors()
        self._driver_factory = driver_factory or self._create_chrome_driver
        self._driver: WebDriver | None = None

    @property
    def driver(self) -> WebDriver:
        if self._driver is None:
            raise RuntimeError("WebDriver has not been started")
        return self._driver

    def _create_chrome_driver(self, options: Any) -> WebDriver:
        return webdriver.Chrome(options=options)

    def _build_options(self) -> webdriver.ChromeOptions:
        options = webdriver.ChromeOptions()
        if self.headless:
            options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--lang=zh-TW")
        if self.user_agent:
            options.add_argument(f"--user-agent={self.user_agent}")
        return options

    def start_driver(self) -> WebDriver:
        """Create and configure the browser once."""
        if self._driver is not None:
            return self._driver

        try:
            driver = self._driver_factory(self._build_options())
            driver.set_page_load_timeout(self.page_load_timeout)
            driver.set_script_timeout(self.page_load_timeout)
        except WebDriverException:
            self._driver = None
            raise
        self._driver = driver
        return driver

    def _wait_for(self, locator: Locator) -> Any:
        return WebDriverWait(self.driver, self.wait_timeout).until(
            expected.presence_of_element_located(locator)
        )

    def wait_for_results(self) -> None:
        """Wait until the result container is rendered and loading has stopped."""
        self._wait_for(self.selectors.results)
        if self.selectors.loading is not None:
            try:
                WebDriverWait(self.driver, self.wait_timeout).until(
                    expected.invisibility_of_element_located(self.selectors.loading)
                )
            except TimeoutException:
                # Some OPAC pages keep a hidden loading node in the DOM. The
                # result container is still a reliable completion signal.
                pass

    def fetch_search_page(self, page_number: int) -> WebDriver:
        if page_number < 1:
            raise ValueError("page_number must be at least 1")
        self.start_driver().get(
            self.search_url_template.format(
                base_url=self.base_url,
                page=page_number,
                offset=(page_number - 1) * self.page_size,
            )
        )
        self.wait_for_results()
        return self.driver

    def fetch_book_detail(self, detail_url: str) -> WebDriver:
        if not detail_url.strip():
            raise ValueError("detail_url must not be empty")
        self.start_driver().get(urljoin(f"{self.base_url}/", detail_url))
        self._wait_for(self.selectors.detail)
        return self.driver

    def iter_book_sources(self, max_pages: int) -> Iterator[WebDriver]:
        if max_pages < 1:
            raise ValueError("max_pages must be at least 1")

        for page_number in range(1, max_pages + 1):
            rendered_page = self.fetch_search_page(page_number)
            if not self.driver.find_elements(*self.selectors.result_rows):
                return
            yield rendered_page

    def close(self) -> None:
        """Close the browser and make the client safe to reuse."""
        if self._driver is None:
            return
        try:
            self._driver.quit()
        finally:
            self._driver = None
