import asyncio
import logging
from pathlib import Path
from typing import ClassVar

import pytest
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from database.connection import DatabaseConnection
from scraper import entrypoint
from scraper.client import WebClient
from scraper.fetcher import SearchResult
from scraper.sync import SQLiteSynchronizer


class FakeClient(WebClient):
    def __init__(self, **kwargs: object) -> None:
        super().__init__()
        self.kwargs = kwargs
        self.closed = False

    async def close(self) -> None:
        self.closed = True


class FakeFetcher:
    pages: ClassVar[list[list[SearchResult]]] = [
        [SearchResult("alma1", "Title 1"), SearchResult("alma2", "Title 2")],
        [SearchResult("alma2", "Title 2"), SearchResult("alma3", "Title 3")],
    ]

    def __init__(self, client: FakeClient) -> None:
        self.client = client
        self.page_index = 0

    async def visit(self, keyword: str | None = None) -> None:
        pass

    async def get_results(self) -> list[SearchResult]:
        return self.pages[self.page_index]

    async def next_page(self) -> bool:
        if self.page_index + 1 >= len(self.pages):
            return False
        self.page_index += 1
        return True


class KeywordFetcher(FakeFetcher):
    keywords: ClassVar[list[str]] = []

    async def visit(self, keyword: str | None = None) -> None:
        assert keyword is not None
        self.keywords.append(keyword)
        self.page_index = 0


class AutoKeywordFetcher:
    pages: ClassVar[dict[str, list[SearchResult]]] = {
        "seed": [SearchResult("alma-seed", "清華大學圖書館")],
        "清華": [SearchResult("alma-qinghua", "圖書館借閱")],
        "大學": [SearchResult("alma-college", None)],
    }
    keywords: ClassVar[list[str]] = []

    def __init__(self, client: FakeClient) -> None:
        self.client = client
        self.results: list[SearchResult] = []

    async def visit(self, keyword: str) -> None:
        self.keywords.append(keyword)
        self.results = self.pages.get(keyword, [])

    async def get_results(self) -> list[SearchResult]:
        return self.results

    async def next_page(self) -> bool:
        return False


class BoundedAutoKeywordFetcher(AutoKeywordFetcher):
    pages: ClassVar[dict[str, list[SearchResult]]] = {
        "seed": [SearchResult("alma-seed", "清華大學圖書館")],
        "清華": [SearchResult("alma-qinghua", "圖書館借閱")],
        "大學": [SearchResult("alma-college", "借閱")],
    }
    keywords: ClassVar[list[str]] = []


class InterruptingFetcher(FakeFetcher):
    async def get_results(self) -> list[SearchResult]:
        raise KeyboardInterrupt


class DetailFetcher:
    def __init__(self, client: FakeClient, book_id: str) -> None:
        self.book_id = book_id

    async def visit(self) -> None:
        pass

    async def get_details(self) -> dict[str, str]:
        return {
            "Title": f"Title {self.book_id}",
            "Author": "Author",
            "Publisher": "Publisher",
            "ISBN": "978-986-123-456-7",
            "Cover": f"https://covers.example.test/{self.book_id}.jpg",
        }


class SkippingDetailFetcher:
    def __init__(self, client: FakeClient, book_id: str) -> None:
        self.book_id = book_id

    async def visit(self) -> None:
        if self.book_id == "alma1":
            raise TimeoutError("detail page unavailable")

    async def get_details(self) -> dict[str, str]:
        return {
            "Title": f"Title {self.book_id}",
            "Author": "Author",
            "Publisher": "Publisher",
            "ISBN": "978-986-123-456-7",
        }


@pytest.mark.asyncio
async def test_crawl_book_ids_creates_client_crawls_and_closes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient()
    monkeypatch.setattr(entrypoint, "SearchListFetcher", FakeFetcher)

    result = await entrypoint.crawl_book_ids(
        tmp_path / "book_ids.txt",
        client_factory=lambda: client,
    )

    assert result.pages_crawled == 2
    assert result.book_ids_found == 3
    assert client.closed
    assert (tmp_path / "book_ids.txt").read_text() == "alma1\nalma2\nalma3\n"


@pytest.mark.asyncio
async def test_crawl_book_ids_stops_when_results_are_empty(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient()
    monkeypatch.setattr(entrypoint, "SearchListFetcher", FakeFetcher)
    FakeFetcher.pages = [[SearchResult("alma1", "Title 1")], []]

    result = await entrypoint.crawl_book_ids(
        tmp_path / "book_ids.txt",
        client_factory=lambda: client,
    )

    assert result.pages_crawled == 1
    assert result.book_ids_found == 1
    FakeFetcher.pages = [
        [SearchResult("alma1", "Title 1"), SearchResult("alma2", "Title 2")],
        [SearchResult("alma2", "Title 2"), SearchResult("alma3", "Title 3")],
    ]


@pytest.mark.asyncio
async def test_crawl_book_ids_searches_each_keyword(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient()
    KeywordFetcher.keywords = []
    monkeypatch.setattr(entrypoint, "SearchListFetcher", KeywordFetcher)

    result = await entrypoint.crawl_book_ids(
        tmp_path / "book_ids.txt",
        keywords=["python", "python", "database"],
        client_factory=lambda: client,
    )

    assert result.pages_crawled == 4
    assert KeywordFetcher.keywords == ["python", "database"]


@pytest.mark.asyncio
async def test_crawl_skips_failed_keyword_or_page_and_continues(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    class RecoveringFetcher:
        def __init__(self, client: FakeClient) -> None:
            self.keyword = ""
            self.page_index = 0

        async def visit(self, keyword: str) -> None:
            self.keyword = keyword
            self.page_index = 0
            if keyword == "visit-fails":
                raise PlaywrightTimeoutError("result page did not load")

        async def get_results(self) -> list[SearchResult]:
            if self.keyword == "page-recovers" and self.page_index == 0:
                raise PlaywrightTimeoutError("result selector timed out")
            if self.keyword == "no-next":
                raise PlaywrightTimeoutError("result selector timed out")
            return [SearchResult(f"alma-{self.keyword}", self.keyword)]

        async def next_page(self) -> bool:
            if self.keyword == "page-recovers" and self.page_index == 0:
                self.page_index = 1
                return True
            if self.keyword == "advance-fails":
                raise PlaywrightTimeoutError("next page did not load")
            return False

    client = FakeClient()
    monkeypatch.setattr(entrypoint, "SearchListFetcher", RecoveringFetcher)
    caplog.set_level(logging.WARNING, logger=entrypoint.Logger.name)
    output_path = tmp_path / "book_ids.txt"

    result = await entrypoint.crawl_book_ids(
        output_path,
        keywords=["visit-fails", "page-recovers", "no-next", "advance-fails", "good"],
        client_factory=lambda: client,
    )

    assert result.pages_crawled == 3
    assert result.book_ids_found == 3
    assert output_path.read_text(encoding="utf-8") == (
        "alma-page-recovers\nalma-advance-fails\nalma-good\n"
    )
    messages = [record.getMessage() for record in caplog.records]
    assert any(
        "Could not open keyword 'visit-fails'" in message for message in messages
    )
    assert any(
        "Could not read keyword 'page-recovers' page 1" in message
        for message in messages
    )
    assert any(
        "No next page after failed keyword 'no-next'" in message for message in messages
    )
    assert any(
        "Could not advance past keyword 'advance-fails'" in message
        for message in messages
    )
    assert client.closed


@pytest.mark.asyncio
async def test_auto_keywords_expand_from_titles_and_deduplicate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger=entrypoint.Logger.name)
    client = FakeClient()
    AutoKeywordFetcher.keywords = []
    monkeypatch.setattr(entrypoint, "SearchListFetcher", AutoKeywordFetcher)
    vocabulary_path = tmp_path / "vocabulary.txt"
    vocabulary_path.write_text("清華,大學,圖書館,借閱", encoding="utf-8")
    output_path = tmp_path / "book_ids.txt"

    result = await entrypoint.crawl_book_ids(
        output_path,
        keywords=["seed"],
        auto_keywords=True,
        tokenizer_vocabulary=vocabulary_path,
        client_factory=lambda: client,
    )

    assert AutoKeywordFetcher.keywords == ["seed", "清華", "大學", "圖書館", "借閱"]
    assert result.book_ids_found == 3
    assert output_path.read_text(encoding="utf-8") == (
        "alma-seed\nalma-qinghua\nalma-college\n"
    )
    assert [
        record.getMessage()
        for record in caplog.records
        if "Added crawl keyword" in record.getMessage()
    ] == [
        "Added crawl keyword '清華' to the pending queue.",
        "Added crawl keyword '大學' to the pending queue.",
        "Added crawl keyword '圖書館' to the pending queue.",
        "Added crawl keyword '借閱' to the pending queue.",
    ]
    assert client.closed


@pytest.mark.asyncio
async def test_auto_keyword_queue_limit_skips_overflow_and_accepts_terms_after_drain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger=entrypoint.Logger.name)
    client = FakeClient()
    BoundedAutoKeywordFetcher.keywords = []
    monkeypatch.setattr(entrypoint, "SearchListFetcher", BoundedAutoKeywordFetcher)
    vocabulary_path = tmp_path / "vocabulary.txt"
    vocabulary_path.write_text("清華,大學,圖書館,借閱", encoding="utf-8")

    await entrypoint.crawl_book_ids(
        tmp_path / "book_ids.txt",
        keywords=["seed"],
        auto_keywords=True,
        keyword_queue_limit=2,
        tokenizer_vocabulary=vocabulary_path,
        client_factory=lambda: client,
    )

    assert BoundedAutoKeywordFetcher.keywords == [
        "seed",
        "清華",
        "大學",
        "圖書館",
        "借閱",
    ]
    messages = [record.getMessage() for record in caplog.records]
    assert (
        "Skipping derived keyword '圖書館': pending queue reached limit 2." in messages
    )
    assert "Skipping derived keyword '借閱': pending queue reached limit 2." in messages
    assert "Added crawl keyword '借閱' to the pending queue." in messages


@pytest.mark.asyncio
async def test_auto_keywords_requires_seed_before_creating_client(
    tmp_path: Path,
) -> None:
    def fail_client_factory() -> FakeClient:
        raise AssertionError("client should not be created")

    with pytest.raises(ValueError, match="requires at least one seed"):
        await entrypoint.crawl_book_ids(
            tmp_path / "book_ids.txt",
            auto_keywords=True,
            client_factory=fail_client_factory,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("keywords", "keyword_queue_limit", "error"),
    [
        (["seed"], 0, "at least 1"),
        (["seed", "another"], 1, "exceeds the keyword queue limit"),
    ],
)
async def test_auto_keywords_validates_queue_limit_before_creating_client(
    tmp_path: Path,
    keywords: list[str],
    keyword_queue_limit: int,
    error: str,
) -> None:
    def fail_client_factory() -> FakeClient:
        raise AssertionError("client should not be created")

    vocabulary_path = tmp_path / "vocabulary.txt"
    vocabulary_path.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        await entrypoint.crawl_book_ids(
            tmp_path / "book_ids.txt",
            keywords=keywords,
            auto_keywords=True,
            keyword_queue_limit=keyword_queue_limit,
            tokenizer_vocabulary=vocabulary_path,
            client_factory=fail_client_factory,
        )


@pytest.mark.asyncio
async def test_crawl_book_ids_closes_client_on_keyboard_interrupt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient()
    monkeypatch.setattr(entrypoint, "SearchListFetcher", InterruptingFetcher)

    with pytest.raises(KeyboardInterrupt):
        await entrypoint.crawl_book_ids(
            tmp_path / "book_ids.txt",
            client_factory=lambda **kwargs: client,
        )

    assert client.closed


@pytest.mark.asyncio
async def test_close_client_gracefully_finishes_after_cancellation() -> None:
    class SlowClient(FakeClient):
        def __init__(self) -> None:
            super().__init__()
            self.close_started = asyncio.Event()
            self.release_close = asyncio.Event()

        async def close(self) -> None:
            self.close_started.set()
            await self.release_close.wait()
            self.closed = True

    client = SlowClient()
    close_task = asyncio.create_task(entrypoint._close_client_gracefully(client))
    await client.close_started.wait()
    close_task.cancel()
    client.release_close.set()

    with pytest.raises(asyncio.CancelledError):
        await close_task
    assert client.closed


def test_cli_parser_has_crawl_options() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(["crawl", "--output", "ids.txt"])

    assert arguments.command == "crawl"
    assert arguments.output == Path("ids.txt")
    assert arguments.database is None
    assert arguments.log_level == "INFO"


def test_cli_parser_accepts_log_level() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(["crawl", "--log-level", "DEBUG"])

    assert arguments.log_level == "DEBUG"


def test_cli_parser_accepts_repeated_keywords() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(
        ["crawl", "--keyword", "python", "--keyword", "database"]
    )

    assert arguments.keywords == ["python", "database"]


def test_cli_parser_accepts_auto_keyword_options() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(
        [
            "crawl",
            "--keyword",
            "清華大學",
            "--auto-keywords",
            "--tokenizer-vocabulary",
            "data/custom-vocabulary.txt",
            "--keyword-queue-limit",
            "25",
        ]
    )

    assert arguments.auto_keywords
    assert arguments.tokenizer_vocabulary == Path("data/custom-vocabulary.txt")
    assert arguments.keyword_queue_limit == 25


def test_auto_keyword_cli_rejects_missing_seed(capsys) -> None:
    from cli.main import main

    assert main(["crawl", "--auto-keywords"]) == 1
    assert "requires at least one --keyword seed" in capsys.readouterr().err


def test_cli_parser_accepts_database_output() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(
        ["crawl", "--database", "data/library.db"]
    )

    assert arguments.output is None
    assert arguments.database == Path("data/library.db")


def test_cli_parser_accepts_tokenizer_download_options() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(
        ["download-tokenizer-vocabulary", "--output", "vocabulary.txt"]
    )

    assert arguments.command == "download-tokenizer-vocabulary"
    assert arguments.output == Path("vocabulary.txt")
    assert arguments.download_path == Path(".cache/dict_clean_tc.txt")


def test_cli_parser_rejects_multiple_output_targets() -> None:
    from cli.main import build_argument_parser

    with pytest.raises(SystemExit):
        build_argument_parser().parse_args(
            ["crawl", "--output", "ids.txt", "--database", "data/library.db"]
        )


@pytest.mark.asyncio
async def test_update_book_details_updates_temporary_records(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_path = tmp_path / "books.db"
    SQLiteSynchronizer(database_path).sync(["alma1"])
    client = FakeClient()
    monkeypatch.setattr(entrypoint, "BookDetailFetcher", DetailFetcher)

    updated = await entrypoint.update_book_details(
        database_path,
        client_factory=lambda: client,
    )

    assert updated == 1
    assert client.closed
    with DatabaseConnection(database_path) as database:
        assert database.raw_conn is not None
        row = database.raw_conn.execute(
            "SELECT title, isbn, cover FROM books WHERE source_id = ?",
            ("alma1",),
        ).fetchone()
    assert row == (
        "Title alma1",
        "9789861234567",
        "https://covers.example.test/alma1.jpg",
    )


@pytest.mark.asyncio
async def test_update_book_details_skips_failed_book_and_continues(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_path = tmp_path / "books.db"
    SQLiteSynchronizer(database_path).sync(["alma1", "alma2"])
    client = FakeClient()
    monkeypatch.setattr(entrypoint, "BookDetailFetcher", SkippingDetailFetcher)

    updated = await entrypoint.update_book_details(
        database_path,
        client_factory=lambda: client,
    )

    assert updated == 1
    assert client.closed


def test_cli_parser_accepts_update_details_command() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(
        ["update-details", "--database", "data/library.db"]
    )

    assert arguments.command == "update-details"
