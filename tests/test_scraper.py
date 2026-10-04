from typing import Any

import pytest
from selenium.common.exceptions import WebDriverException

from scraper.client import LibraryClient
from scraper.normalizer import BookNormalizer
from scraper.parser import LibraryParser
from scraper.sync import CrawlSynchronizer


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


def test_normalizer_builds_database_facing_book_model() -> None:
    book = BookNormalizer().normalize(
        {
            "source_id": "alma1",
            "detail_url": "https://example.test/detail",
            "title": " 書名 ",
            "authors": ["作者 A", "作者 B", "作者 A"],
            "publisher": ["出版者"],
            "subjects": ["主題一", "主題二"],
            "keywords": ["keyword"],
            "isbn": ["978-1234567890"],
            "publish_year": "2017.",
            "edition": "第 2 版",
        }
    )

    assert book["title"] == "書名"
    assert book["authors"] == ["作者 A", "作者 B"]
    assert book["publish_year"] == 2017
    assert book["edition"] == 2
    assert book["isbn"] == "9781234567890"
    assert len(book["raw_hash"]) == 64


class FakeClient:
    def __init__(self, page: FakeElement) -> None:
        self.page = page
        self.closed = False

    def iter_book_sources(self, _max_pages: int):
        yield self.page

    def fetch_book_detail(self, _detail_url: str) -> FakeElement:
        return self.page

    def close(self) -> None:
        self.closed = True


class FakeParser:
    def parse_search_results(self, _page: FakeElement) -> list[dict[str, str]]:
        return [{"source_id": "alma990123", "detail_url": "/detail"}]

    def parse_book_detail(
        self, _page: FakeElement, source_id: str, detail_url: str
    ) -> dict[str, str]:
        return {"source_id": source_id, "detail_url": detail_url, "title": "測試"}


class FakeNormalizer:
    def normalize(self, book: dict[str, str]) -> dict[str, str]:
        return book


class FakeRepository:
    def __init__(self) -> None:
        self.finished: dict[str, object] | None = None

    def create_crawl_run(self) -> int:
        return 1

    def upsert_book(self, _book: dict[str, str]) -> str:
        return "created"

    def finish_crawl_run(self, _run_id: int, statistics: dict[str, object]) -> None:
        self.finished = statistics


def test_synchronizer_closes_client_and_records_statistics() -> None:
    client = FakeClient(make_search_driver())
    repository = FakeRepository()
    synchronizer = CrawlSynchronizer(
        client,
        FakeParser(),
        FakeNormalizer(),
        repository,
    )

    statistics = synchronizer.run(1)

    assert client.closed
    assert statistics["records_seen"] == 1
    assert statistics["records_created"] == 1
    assert repository.finished == statistics


def test_synchronizer_rejects_invalid_page_count() -> None:
    synchronizer = CrawlSynchronizer(
        FakeClient(make_search_driver()),
        FakeParser(),
        FakeNormalizer(),
        FakeRepository(),
    )

    with pytest.raises(ValueError, match="at least 1"):
        synchronizer.run(0)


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
