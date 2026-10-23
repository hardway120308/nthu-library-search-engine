from pathlib import Path

import pytest

import scraper.entrypoint as entrypoint


class FakeClient:
    def __init__(self, **kwargs: object) -> None:
        self.kwargs = kwargs
        self.closed = False

    async def close(self) -> None:
        self.closed = True


class FakeFetcher:
    pages = [["book-1", "book-2"], ["book-2", "book-3"]]

    def __init__(self, client: FakeClient) -> None:
        self.client = client
        self.page_index = 0

    async def visit(self) -> None:
        pass

    async def get_results(self) -> list[str]:
        return self.pages[self.page_index]

    async def has_next_page(self) -> bool:
        return self.page_index + 1 < len(self.pages)

    async def next_page(self) -> None:
        self.page_index += 1


class InterruptingFetcher(FakeFetcher):
    async def get_results(self) -> list[str]:
        raise KeyboardInterrupt


@pytest.mark.asyncio
async def test_crawl_book_ids_creates_client_crawls_and_closes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient()
    monkeypatch.setattr(entrypoint, "SearchListFetcher", FakeFetcher)

    result = await entrypoint.crawl_book_ids(
        tmp_path / "book_ids.txt",
        client_factory=lambda **kwargs: client,
    )

    assert result.pages_crawled == 2
    assert result.book_ids_found == 3
    assert client.closed
    assert (tmp_path / "book_ids.txt").read_text() == "book-1\nbook-2\nbook-3\n"


@pytest.mark.asyncio
async def test_crawl_book_ids_stops_when_results_are_empty(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient()
    monkeypatch.setattr(entrypoint, "SearchListFetcher", FakeFetcher)
    FakeFetcher.pages = [["book-1"], []]

    result = await entrypoint.crawl_book_ids(
        tmp_path / "book_ids.txt",
        client_factory=lambda **kwargs: client,
    )

    assert result.pages_crawled == 1
    assert result.book_ids_found == 1
    FakeFetcher.pages = [["book-1", "book-2"], ["book-2", "book-3"]]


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


def test_cli_parser_has_crawl_options() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(
        ["crawl", "--output", "ids.txt", "--headless"]
    )

    assert arguments.command == "crawl"
    assert arguments.output == Path("ids.txt")
    assert arguments.headless
    assert arguments.log_level == "INFO"


def test_cli_parser_accepts_log_level() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(
        ["crawl", "--log-level", "DEBUG"]
    )

    assert arguments.log_level == "DEBUG"
