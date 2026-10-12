"""Parser for Selenium-rendered Primo search and detail pages."""

from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin
import re
import json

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
        "[data-field-name], [data-details-label], dl, [itemprop]"
    )
    detail_metadata: str = (
        "meta[name], meta[property], [itemprop], "
        "prm-metadata .metadata-field, prm-full-view .metadata-field"
    )
    availability_row: str = (
        "prm-physical-items .list-item, prm-get-it .list-item, "
        "[data-availability-row], prm-holding, prm-item, prm-location-items"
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
                    "authors": self._text(
                        self._first(item, self.selectors.result_author)
                    ),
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
        cover = self._first(
            root,
            "img[itemprop='image'], img.cover-image, prm-brief-result img, img",
        )
        if cover is not None:
            cover_url = cover.get_attribute("src") or cover.get_attribute("data-src")
            if cover_url:
                raw_book["cover_url"] = urljoin(self.base_url, cover_url)
        raw_book.update(self._parse_detail_metadata(root))
        raw_book.update(self._parse_structured_metadata(rendered_page))
        raw_book = self._canonicalize_fields(raw_book)
        return raw_book

    def _parse_detail_metadata(self, root: WebElement) -> dict[str, Any]:
        fields: dict[str, Any] = {}
        for field in root.find_elements(By.CSS_SELECTOR, self.selectors.detail_fields):
            name = (
                field.get_attribute("data-field-name")
                or field.get_attribute("data-details-label")
                or field.get_attribute("itemprop")
            )
            value = self._text(field)
            if field.tag_name.lower() == "meta":
                value = field.get_attribute("content")
            if name == field.get_attribute("data-details-label"):
                value = self._details_value(field)
            if not name:
                label = self._first(field, "dt, .label, .field-label")
                name = self._text(label)
                value_element = self._first(field, "dd, .value, .field-value")
                value = self._text(value_element) or value
            if name and value:
                fields[self._field_key(name)] = value
                if self._field_key(name) == "identifier":
                    isbn = re.findall(
                        r"ISBN\s*:\s*([0-9Xx][0-9Xx\-\s]{8,})",
                        value,
                        flags=re.IGNORECASE,
                    )
                    if isbn:
                        fields["isbn"] = isbn
        return fields

    def _details_value(self, label: WebElement) -> str | list[str] | None:
        parent = label.find_elements(By.XPATH, "./../..")
        if not parent:
            return self._text(label)
        lines = [line.strip() for line in parent[0].text.splitlines() if line.strip()]
        if len(lines) > 1:
            values = lines[1:]
            return values if len(values) > 1 else values[0]
        return None

    def _parse_structured_metadata(self, page: WebDriver) -> dict[str, Any]:
        fields: dict[str, Any] = {}
        for script in page.find_elements(
            By.CSS_SELECTOR, 'script[type="application/ld+json"]'
        ):
            text = self._text(script)
            if not text:
                continue
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict):
                for key in (
                    "name",
                    "author",
                    "isbn",
                    "publisher",
                    "description",
                    "image",
                ):
                    if key in data:
                        fields[key] = data[key]
        return fields

    @staticmethod
    def _field_key(name: str) -> str:
        return re.sub(r"[^a-z0-9_]+", "_", name.strip().lower()).strip("_")

    def _canonicalize_fields(self, fields: dict[str, Any]) -> dict[str, Any]:
        aliases = {
            "isbn_10": "isbn",
            "isbn_13": "isbn",
            "isbn": "isbn",
            "name": "title",
            "author": "authors",
            "creator": "authors",
            "subject": "subjects",
            "keyword": "keywords",
            "keywords": "keywords",
            "creationdate": "publish_year",
            "addtitle": "alternative_title",
            "genre": "genre",
            "edition": "edition",
            "series": "series",
            "identifier": "identifier",
            "lds04": "related_title",
            "出版者": "publisher",
            "出版商": "publisher",
            "出版年": "publish_year",
            "出版日期": "publish_year",
            "語言": "language",
            "主題": "subjects",
            "摘要": "description",
            "內容簡介": "description",
            "封面": "cover_url",
        }
        canonical: dict[str, Any] = {}
        for key, value in fields.items():
            target = aliases.get(key, key)
            if target not in canonical or not canonical[target]:
                canonical[target] = value
        return canonical

    def parse_availability(self, rendered_page: WebDriver) -> list[dict[str, str | None]]:
        rows = rendered_page.find_elements(
            By.CSS_SELECTOR, self.selectors.availability_row
        )
        availability: list[dict[str, str | None]] = []
        for row in rows:
            text = self._text(row)
            if row.tag_name.lower() == "prm-location-items":
                availability.append(self._parse_location_text(text))
                continue
            availability.append(
                {
                    "text": text,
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

    @staticmethod
    def _parse_location_text(text: str | None) -> dict[str, str | None]:
        value = text or ""
        status = re.search(r"狀態[：:]\s*(.+)", value)
        call_number = re.search(r"索書號[：:]\s*(.+)", value)
        lines = [line.strip() for line in value.splitlines() if line.strip()]
        location = lines[1] if len(lines) > 1 else None
        if location is None:
            location_match = re.search(
                r"館藏地/館藏狀態\s+(.+?)\s+目前可獲得", value
            )
            location = location_match.group(1).strip() if location_match else None
        if call_number is None:
            call_number = re.search(r";\s*([^;]+?)\s*$", value)
        return {
            "text": text,
            "location": location,
            "call_number": call_number.group(1).strip() if call_number else None,
            "status": status.group(1).splitlines()[0].strip() if status else None,
        }
