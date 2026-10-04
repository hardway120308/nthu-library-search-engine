from typing import Any

import pytest
from selenium.common.exceptions import WebDriverException

from scraper.client import LibraryClient
from scraper.normalizer import BookNormalizer
from scraper.parser import LibraryParser


class FakeElement:
    def __init__(
        self,
        text: str = "",
        attributes: dict[str, str] | None = None,
        children: dict[str, Any] | None = None,
    ) -> None:
        self.text = text
        self.attributes = attributes or {}
        self.children = children or {}
        self.tag_name = self.attributes.get("tag_name", "div")

    def find_elements(self, _by: str, selector: str) -> list["FakeElement"]:
        value = self.children.get(selector, [])
        return value if isinstance(value, list) else [value]

    def get_attribute(self, name: str) -> str | None:
        return self.attributes.get(name)


def make_search_driver() -> FakeElement:
    result = FakeElement(
        children={
            "[data-recordid]": FakeElement(
                attributes={"data-recordid": "alma990123"}
            ),
            'a[href*="/discovery/fulldisplay"]': FakeElement(
                attributes={"href": "/discovery/fulldisplay?docid=alma990123"}
            ),
            (
                "prm-brief-result .item-title, prm-brief-result h3, "
                ".result-item-text h3, .result-item-text"
            ): FakeElement(text="測試書名"),
        }
    )
    container = FakeElement(
        children={"prm-brief-result-container.list-item": [result]}
    )
    return FakeElement(children={"#searchResultsContainer": [container]})


def test_parser_extracts_primo_search_result() -> None:
    parser = LibraryParser(base_url="https://nthu.primo.exlibrisgroup.com")

    records = parser.parse_search_results(make_search_driver())

    assert records == [
        {
            "source_id": "alma990123",
            "detail_url": (
                "https://nthu.primo.exlibrisgroup.com/"
                "discovery/fulldisplay?docid=alma990123"
            ),
            "title": "測試書名",
            "authors": None,
            "publish_year": None,
        }
    ]


def test_parser_extracts_availability() -> None:
    parser = LibraryParser()
    row = FakeElement(
        text="清大總圖 123 可借閱",
        children={
            "[data-location], .location, .library": FakeElement(text="清大總圖"),
            "[data-call-number], .call-number, .callno": FakeElement(text="123"),
            "[data-status], .status, .availability": FakeElement(text="可借閱"),
        },
    )
    page = FakeElement(
        children={
            (
                "prm-physical-items .list-item, prm-get-it .list-item, "
                "[data-availability-row], prm-holding, prm-item, prm-location-items"
            ): [row]
        }
    )

    assert parser.parse_availability(page) == [
        {
            "text": "清大總圖 123 可借閱",
            "location": "清大總圖",
            "call_number": "123",
            "status": "可借閱",
        }
    ]


def test_parser_extracts_detail_fields_and_canonicalizes_labels() -> None:
    parser = LibraryParser()
    title = FakeElement(text="書名")
    field = FakeElement(
        text="作者 王小明",
        attributes={"data-field-name": "author"},
        children={"dd, .value, .field-value": FakeElement(text="王小明")},
    )
    isbn = FakeElement(
        text="9781234567890",
        attributes={"itemprop": "isbn"},
    )
    root = FakeElement(
        children={
            "prm-full-view, prm-full-view-after, main": FakeElement(
                children={
                    "prm-full-view .item-title, prm-full-view h1, prm-full-view-after h1, h1": title,
                    (
                        "prm-full-view .field, prm-full-view-after .field, "
                        "[data-field-name], [data-details-label], dl, [itemprop]"
                    ): [field, isbn],
                }
            )
        }
    )

    book = parser.parse_book_detail(root, "alma1", "https://example.test/detail")

    assert book["title"] == "書名"
    assert book["authors"] == "作者 王小明"
    assert book["isbn"] == "9781234567890"


def test_normalizer_is_not_implemented() -> None:
    with pytest.raises(NotImplementedError):
        BookNormalizer()


class FlakyDriver:
    def __init__(self, fail_get: bool) -> None:
        self.fail_get = fail_get
        self.quit_called = False

    def set_page_load_timeout(self, _value: float) -> None:
        pass

    def set_script_timeout(self, _value: float) -> None:
        pass

    def get(self, _url: str) -> None:
        if self.fail_get:
            raise WebDriverException("net::ERR_CONNECTION_RESET")

    def quit(self) -> None:
        self.quit_called = True


def test_client_retries_connection_reset_with_a_new_driver() -> None:
    drivers = [FlakyDriver(fail_get=True), FlakyDriver(fail_get=False)]

    def factory(_options: object) -> FlakyDriver:
        return drivers.pop(0)

    client = LibraryClient(
        "https://example.test",
        driver_factory=factory,
        navigation_retries=1,
        retry_backoff_seconds=0,
    )

    result = client._navigate_with_retries(
        "https://example.test/book",
        lambda: None,
        operation="test navigation",
    )

    assert result is not None
    assert len(drivers) == 0
