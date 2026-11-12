"""Command-line interface for scraper workflows."""

import argparse
import asyncio
import logging
from pathlib import Path

from scraper.entrypoint import crawl_book_ids

Logger = logging.getLogger(__name__)
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"


def configure_logging(level: str) -> None:
    """Configure terminal logging for CLI commands."""
    logging.basicConfig(
        level=getattr(logging, level),
        format=LOG_FORMAT,
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nthu-library-search-engine",
        description="Crawl NTHU library search results and persist book IDs.",
    )
    subparsers = parser.add_subparsers(dest="command")
    crawl_parser = subparsers.add_parser(
        "crawl",
        help="crawl search-result book IDs and save them to a text file",
    )
    crawl_parser.add_argument(
        "--keyword",
        dest="keywords",
        action="append",
        metavar="TEXT",
        help="keyword to search; repeat this option to search multiple keywords",
    )
    crawl_parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/book_ids.txt"),
        help="text file for one book ID per line (default: data/book_ids.txt)",
    )
    crawl_parser.add_argument(
        "--storage-state",
        type=Path,
        default=Path(".auth/nthu-storage-state.json"),
        help="Playwright storage-state file (default: .auth/nthu-storage-state.json)",
    )
    crawl_parser.add_argument(
        "--headless",
        action="store_true",
        help="run Chromium without opening a visible browser",
    )
    crawl_parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        default="INFO",
        help="logging verbosity (default: INFO)",
    )
    return parser


def run_crawl_command(arguments: argparse.Namespace) -> int:
    configure_logging(arguments.log_level)
    try:
        result = asyncio.run(
            crawl_book_ids(
                arguments.output,
                keywords=arguments.keywords,
                headless=arguments.headless,
                storage_state_path=arguments.storage_state,
            )
        )
    except KeyboardInterrupt:
        Logger.info("Crawl interrupted; browser shut down.")
        return 130
    except (OSError, RuntimeError, ValueError) as error:
        Logger.error("Crawl failed: %s", error)
        return 1

    print(
        f"Crawled {result.pages_crawled} page(s), found "
        f"{result.book_ids_found} unique book ID(s). Saved to {arguments.output}."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_argument_parser()
    arguments = parser.parse_args(argv)
    if arguments.command == "crawl":
        return run_crawl_command(arguments)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
