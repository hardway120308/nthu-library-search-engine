"""Command-line interface for scraper workflows."""

import argparse
import asyncio
import logging
from pathlib import Path

from cli.tokenizer import (
    CASSOTIS_TRADITIONAL_DICTIONARY_URL,
    download_tokenizer_vocabulary,
)
from scraper.entrypoint import crawl_book_ids, update_book_details
from scraper.sync import SQLiteSynchronizer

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
    output_group = crawl_parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "--output",
        type=Path,
        default=None,
        help="text file for one book ID per line (default: data/book_ids.txt)",
    )
    output_group.add_argument(
        "--database",
        type=Path,
        help="SQLite database file for temporary book records",
    )
    crawl_parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        default="INFO",
        help="logging verbosity (default: INFO)",
    )
    details_parser = subparsers.add_parser(
        "update-details",
        help="fetch details for temporary book records in SQLite",
    )
    details_parser.add_argument(
        "--database",
        type=Path,
        required=True,
        help="SQLite database containing temporary book records",
    )
    details_parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        default="INFO",
        help="logging verbosity (default: INFO)",
    )
    tokenizer_parser = subparsers.add_parser(
        "download-tokenizer-vocabulary",
        help="download and prepare the Traditional Chinese tokenizer vocabulary",
    )
    tokenizer_parser.add_argument(
        "--source-url",
        default=CASSOTIS_TRADITIONAL_DICTIONARY_URL,
        help="URL of the source TSV dictionary",
    )
    tokenizer_parser.add_argument(
        "--download-path",
        type=Path,
        default=Path(".cache/dict_clean_tc.txt"),
        help="local path for the downloaded source dictionary",
    )
    tokenizer_parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/tokenizer/cassotis_tc.txt"),
        help="output path for the MapLoader vocabulary",
    )
    return parser


def run_crawl_command(arguments: argparse.Namespace) -> int:
    configure_logging(arguments.log_level)
    output_path = arguments.output or Path("data/book_ids.txt")
    synchronizer = (
        SQLiteSynchronizer(arguments.database)
        if arguments.database is not None
        else None
    )
    try:
        result = asyncio.run(
            crawl_book_ids(
                output_path,
                keywords=arguments.keywords,
                synchronizer=synchronizer,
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
        f"{result.book_ids_found} unique book ID(s). "
        f"Saved to {arguments.database or output_path}."
    )
    return 0


def run_update_details_command(arguments: argparse.Namespace) -> int:
    configure_logging(arguments.log_level)
    try:
        updated = asyncio.run(update_book_details(arguments.database))
    except KeyboardInterrupt:
        Logger.info("Detail update interrupted; browser shut down.")
        return 130
    except (OSError, RuntimeError, ValueError) as error:
        Logger.error("Detail update failed: %s", error)
        return 1

    print(f"Updated details for {updated} book(s) in {arguments.database}.")
    return 0


def run_download_tokenizer_vocabulary_command(arguments: argparse.Namespace) -> int:
    try:
        count = download_tokenizer_vocabulary(
            arguments.source_url,
            arguments.download_path,
            arguments.output,
        )
    except (OSError, ValueError) as error:
        Logger.error("Tokenizer vocabulary download failed: %s", error)
        return 1

    print(f"Wrote {count} unique word(s) to {arguments.output}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_argument_parser()
    arguments = parser.parse_args(argv)
    if arguments.command == "crawl":
        return run_crawl_command(arguments)
    if arguments.command == "update-details":
        return run_update_details_command(arguments)
    if arguments.command == "download-tokenizer-vocabulary":
        return run_download_tokenizer_vocabulary_command(arguments)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
