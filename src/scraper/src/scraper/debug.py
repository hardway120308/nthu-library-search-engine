"""Interactive NTHU Primo scraper entrypoint."""

import argparse
import json
from pathlib import Path

from scraper.client import ClientSelectors, LibraryClient
from scraper.parser import LibraryParser, ParserSelectors

NTHU_SEARCH_URL = "https://nthu.primo.exlibrisgroup.com/discovery/search"
NTHU_SEARCH_TEMPLATE = (
    "{base_url}?query=any,contains,1&tab=Everything"
    "&search_scope=MyInst_and_CI_NoResearch"
    "&vid=886UST_NTHU:886UST_NTHU"
    "&mfacet=rtype,include,books,1"
    "&mfacet=lang,include,chi,1&mfacet=lang,include,eng,1"
    "&lang=zh-tw&offset={offset}"
)

NTHU_CLIENT_SELECTORS = ClientSelectors(
    results=("css selector", "#searchResultsContainer"),
    result_rows=("css selector", "prm-brief-result-container.list-item"),
    detail=("css selector", "prm-full-view, prm-full-view-after, main"),
    loading=("css selector", "prm-progress-bar, .loading"),
)

NTHU_PARSER_SELECTORS = ParserSelectors()


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-pages", type=int, default=1)
    parser.add_argument("--max-books", type=int, default=3)
    parser.add_argument("--headed", action="store_true")
    parser.add_argument("--dump-dir", type=Path)
    return parser


def run_debug(
    *,
    max_pages: int,
    max_books: int,
    headed: bool,
    dump_dir: Path | None = None,
) -> list[dict[str, object]]:
    if max_pages < 1 or max_books < 1:
        raise ValueError("max-pages and max-books must be at least 1")

    client = LibraryClient(
        NTHU_SEARCH_URL,
        search_url_template=NTHU_SEARCH_TEMPLATE,
        headless=not headed,
        selectors=NTHU_CLIENT_SELECTORS,
    )
    parser = LibraryParser(
        base_url="https://nthu.primo.exlibrisgroup.com",
        selectors=NTHU_PARSER_SELECTORS,
    )
    books: list[dict[str, object]] = []
    try:
        for page_number, rendered_page in enumerate(
            client.iter_book_sources(max_pages), start=1
        ):
            if dump_dir is not None:
                dump_dir.mkdir(parents=True, exist_ok=True)
                (dump_dir / f"search-{page_number}.html").write_text(
                    rendered_page.page_source,
                    encoding="utf-8",
                )

            for result in parser.parse_search_results(rendered_page):
                if len(books) >= max_books:
                    return books
                detail_page = client.fetch_book_detail(result["detail_url"])
                book = parser.parse_book_detail(
                    detail_page,
                    result["source_id"],
                    result["detail_url"],
                )
                books.append(book)
                print(json.dumps(book, ensure_ascii=False, indent=2))
    finally:
        client.close()
    return books


def main() -> int:
    arguments = build_argument_parser().parse_args()
    run_debug(
        max_pages=arguments.max_pages,
        max_books=arguments.max_books,
        headed=arguments.headed,
        dump_dir=arguments.dump_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
