"""Parser for Selenium-rendered Primo search and detail pages."""

from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement


@dataclass(frozen=True)
class ParserSelectors:
    """Selectors for NTHU Primo's current rendered DOM.

    Primo is an Angular application, so these selectors intentionally use
    stable ids, data attributes, and component names rather than generated
    class names. They remain injectable because the UI can change.
    """

    result_container: str = "#searchResultsContainer"
    result_item: str = "prm-brief-result-container.list-item"
    record_id: str = "[data-recordid]"
    detail_link: str = 'a[href*="/discovery/fulldisplay"]'
    result_title: str = (
        "prm-brief-result .item-title, prm-brief-result h3, "
        ".result-item-text h3, .result-item-text"
    )
    result_author: str = (
        "prm-brief-result .item-detail, prm-brief-result .author, "
        ".result-item-text .author"
    )
    result_year: str = (
        "prm-brief-result .publication, prm-brief-result .date, "
        ".result-item-text .date"
    )
    detail_root: str = "prm-full-view, prm-full-view-after, main"
    detail_title: str = (
        "prm-full-view .item-title, prm-full-view h1, "
        "prm-full-view-after h1, h1"
    )
    detail_fields: str = (
        "prm-full-view .field, prm-full-view-after .field, "
        "[data-field-name]"
    )
    availability_row: str = (
        "prm-physical-items .list-item, prm-get-it .list-item, "
        "[data-availability-row]"
    )


class LibraryParser:
    def __init__(
        self,
        *,
        base_url: str = "",
        selectors: ParserSelectors | None = None,
    ) -> None:
        self.base_url = base_url
        self.selectors = selectors or ParserSelectors()

    @staticmethod
    def _text(element: WebElement | None) -> str | None:
        if element is None:
            return None
        value = " ".join(element.text.split())
        return value or None

    @staticmethod
    def _first(element: WebElement, selector: str) -> WebElement | None:
        matches = element.find_elements(By.CSS_SELECTOR, selector)
        return matches[0] if matches else None

    def parse_search_results(self, rendered_page: WebDriver) -> list[dict[str, Any]]:
        """Extract result metadata without navigating to detail pages."""
        container = rendered_page.find_elements(
            By.CSS_SELECTOR, self.selectors.result_container
        )
        if not container:
            return []

        records: list[dict[str, Any]] = []
        for item in container[0].find_elements(
            By.CSS_SELECTOR, self.selectors.result_item
        ):
            record_element = self._first(item, self.selectors.record_id)
            source_id = (
                record_element.get_attribute("data-recordid")
                if record_element is not None
                else item.get_attribute("data-recordid")
            )
            link = self._first(item, self.selectors.detail_link)
            detail_url = link.get_attribute("href") if link is not None else None
            if not source_id or not detail_url:
                continue

            title = self._text(self._first(item, self.selectors.result_title))
            records.append(
                {
                    "source_id": source_id,
                    "detail_url": urljoin(self.base_url, detail_url),
                    "title": title,
                    "authors": self._text(self._first(item, self.selectors.result_author)),
                    "publish_year": self._text(
                        self._first(item, self.selectors.result_year)
                    ),
                }
            )
        return records

    def parse_book_detail(
        self,
        rendered_page: WebDriver,
        source_id: str,
        detail_url: str,
    ) -> dict[str, Any]:
        """Extract book fields and availability from a rendered detail page."""
        root = self._first(rendered_page, self.selectors.detail_root)
        if root is None:
            raise ValueError(f"detail page has no root for source_id={source_id}")

        raw_book: dict[str, Any] = {
            "source_id": source_id,
            "detail_url": detail_url,
            "title": self._text(self._first(root, self.selectors.detail_title)),
            "availability": self.parse_availability(rendered_page),
        }
        for field in root.find_elements(By.CSS_SELECTOR, self.selectors.detail_fields):
            name = field.get_attribute("data-field-name")
            if not name:
                label = self._first(field, "dt, .label, .field-label")
                name = self._text(label)
            value = self._text(self._first(field, "dd, .value, .field-value"))
            if name and value:
                raw_book[name.strip().lower().replace(" ", "_")] = value
        return raw_book

    def parse_availability(self, rendered_page: WebDriver) -> list[dict[str, str | None]]:
        rows = rendered_page.find_elements(
            By.CSS_SELECTOR, self.selectors.availability_row
        )
        availability: list[dict[str, str | None]] = []
        for row in rows:
            availability.append(
                {
                    "text": self._text(row),
                    "location": self._text(
                        self._first(row, "[data-location], .location, .library")
                    ),
                    "call_number": self._text(
                        self._first(row, "[data-call-number], .call-number, .callno")
                    ),
                    "status": self._text(
                        self._first(row, "[data-status], .status, .availability")
                    ),
                }
            )
        return availability
