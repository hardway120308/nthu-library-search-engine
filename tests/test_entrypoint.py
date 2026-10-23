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

    async def next_page(self) -> None:
        self.page_index += 1


@pytest.mark.asyncio
async def test_crawl_book_ids_creates_client_crawls_and_closes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient()
    monkeypatch.setattr(entrypoint, "SearchListFetcher", FakeFetcher)

    result = await entrypoint.crawl_book_ids(
        tmp_path / "book_ids.txt",
        max_pages=2,
        client_factory=lambda **kwargs: client,
    )

    assert result.pages_crawled == 2
    assert result.book_ids_found == 3
    assert client.closed
    assert (tmp_path / "book_ids.txt").read_text() == "book-1\nbook-2\nbook-3\n"


@pytest.mark.asyncio
async def test_crawl_book_ids_validates_max_pages(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="max_pages"):
        await entrypoint.crawl_book_ids(tmp_path / "book_ids.txt", max_pages=0)


def test_cli_parser_has_crawl_options() -> None:
    from cli.main import build_argument_parser

    arguments = build_argument_parser().parse_args(
        ["crawl", "--output", "ids.txt", "--max-pages", "3", "--headless"]
    )

    assert arguments.command == "crawl"
    assert arguments.output == Path("ids.txt")
    assert arguments.max_pages == 3
    assert arguments.headless
