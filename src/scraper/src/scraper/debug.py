"""Interactive NTHU Primo scraper entrypoint."""

import argparse
import json
import logging
from pathlib import Path
from typing import TextIO

from selenium.common.exceptions import TimeoutException, WebDriverException

from .client import ClientSelectors, LibraryClient
from .parser import LibraryParser, ParserSelectors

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
logger = logging.getLogger(__name__)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-pages", type=int, default=5)
    parser.add_argument("--max-books", type=int, default=10)
    parser.add_argument("--headed", action="store_true")
    parser.add_argument("--dump-dir", type=Path)
    parser.add_argument(
        "--output-file",
        type=Path,
        help="write each raw book record as one JSON object per line",
    )
    parser.add_argument(
        "--detail-retries",
        type=int,
        default=1,
        help="retries for a detail page that times out (default: 1)",
    )
    parser.add_argument(
        "--navigation-retries",
        type=int,
        default=3,
        help="browser navigation retries for connection errors (default: 3)",
    )
    parser.add_argument(
        "--retry-backoff",
        type=float,
        default=2,
        help="initial seconds between retries; doubles after each failure",
    )
    return parser


def run_debug(
    *,
    max_pages: int,
    max_books: int,
    headed: bool,
    dump_dir: Path | None = None,
    output_file: Path | None = None,
    detail_retries: int = 1,
    navigation_retries: int = 3,
    retry_backoff: float = 2,
) -> list[dict[str, object]]:
    if max_pages < 1 or max_books < 1:
        raise ValueError("max-pages and max-books must be at least 1")
    if detail_retries < 0 or navigation_retries < 0 or retry_backoff < 0:
        raise ValueError("retry values cannot be negative")

    client = LibraryClient(
        NTHU_SEARCH_URL,
        search_url_template=NTHU_SEARCH_TEMPLATE,
        headless=not headed,
        selectors=NTHU_CLIENT_SELECTORS,
        navigation_retries=navigation_retries,
        retry_backoff_seconds=retry_backoff,
    )
    parser = LibraryParser(
        base_url="https://nthu.primo.exlibrisgroup.com",
        selectors=NTHU_PARSER_SELECTORS,
    )
    books: list[dict[str, object]] = []
    output: TextIO | None = None
    try:
        if output_file is not None:
            output_file.parent.mkdir(parents=True, exist_ok=True)
            output = output_file.open("w", encoding="utf-8")

        for page_number, rendered_page in enumerate(
            client.iter_book_sources(max_pages), start=1
        ):
            if dump_dir is not None:
                _write_search_snapshot(dump_dir, page_number, rendered_page.page_source)

            for result in parser.parse_search_results(rendered_page):
                if len(books) >= max_books:
                    return books
                try:
                    book = _fetch_book_detail(
                        client, parser, result, detail_retries
                    )
                except (TimeoutException, WebDriverException, ValueError) as error:
                    _print_failure(result["source_id"], error)
                    if dump_dir is not None:
                        _write_detail_failure_snapshot(
                            dump_dir, result["source_id"], client.driver.page_source
                        )
                    continue
                books.append(book)
                _write_book_record(book, output)
    finally:
        if output is not None:
            output.close()
        client.close()
    return books


def _fetch_book_detail(
    client: LibraryClient,
    parser: LibraryParser,
    result: dict[str, object],
    detail_retries: int,
) -> dict[str, object]:
    """Fetch and parse one detail page, retrying transient browser failures."""
    for attempt in range(detail_retries + 1):
        try:
            detail_page = client.fetch_book_detail(str(result["detail_url"]))
            return parser.parse_book_detail(
                detail_page,
                str(result["source_id"]),
                str(result["detail_url"]),
            )
        except (TimeoutException, WebDriverException) as error:
            if attempt == detail_retries:
                raise
            logger.warning(
                "Retrying source_id=%s after detail page failure (%d/%d): %s",
                result["source_id"],
                attempt + 1,
                detail_retries,
                type(error).__name__,
            )
    raise RuntimeError("detail page retry loop ended unexpectedly")


def _write_book_record(book: dict[str, object], output: TextIO | None) -> None:
    """Write one raw record to the terminal and optionally to JSONL."""
    serialized = json.dumps(book, ensure_ascii=False, indent=2)
    print(serialized)
    if output is not None:
        output.write(json.dumps(book, ensure_ascii=False) + "\n")
        output.flush()


def _write_search_snapshot(
    dump_dir: Path, page_number: int, page_source: str
) -> None:
    dump_dir.mkdir(parents=True, exist_ok=True)
    (dump_dir / f"search-{page_number}.html").write_text(
        page_source, encoding="utf-8"
    )


def _write_detail_failure_snapshot(
    dump_dir: Path, source_id: object, page_source: str
) -> None:
    dump_dir.mkdir(parents=True, exist_ok=True)
    (dump_dir / f"detail-failed-{source_id}.html").write_text(
        page_source, encoding="utf-8"
    )


def _print_failure(source_id: object, error: Exception) -> None:
    print(
        f"Skipping source_id={source_id}: "
        f"{type(error).__name__}: {error}"
    )


def main() -> int:
    arguments = build_argument_parser().parse_args()
    run_debug(
        max_pages=arguments.max_pages,
        max_books=arguments.max_books,
        headed=arguments.headed,
        dump_dir=arguments.dump_dir,
        output_file=arguments.output_file,
        detail_retries=arguments.detail_retries,
        navigation_retries=arguments.navigation_retries,
        retry_backoff=arguments.retry_backoff,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
