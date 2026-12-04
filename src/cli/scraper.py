"""CLI commands for scraper workflows."""

import argparse
import asyncio
import logging
from pathlib import Path

from scraper.entrypoint import (
    DEFAULT_KEYWORD_QUEUE_LIMIT,
    crawl_book_ids,
    update_book_details,
)
from scraper.sync import SQLiteSynchronizer

Logger = logging.getLogger(__name__)
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"


def configure_logging(level: str) -> None:
    """Configure terminal logging for scraper commands."""
    logging.basicConfig(
        level=getattr(logging, level),
        format=LOG_FORMAT,
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )


def add_scraper_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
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
        "--auto-keywords",
        action="store_true",
        help="recursively derive more search keywords from result titles",
    )
    crawl_parser.add_argument(
        "--tokenizer-vocabulary",
        type=Path,
        default=Path("data/tokenizer/cassotis_tc.txt"),
        help="tokenizer vocabulary file used by automatic keyword mode",
    )
    crawl_parser.add_argument(
        "--keyword-queue-limit",
        type=int,
        default=DEFAULT_KEYWORD_QUEUE_LIMIT,
        help=(
            "maximum number of pending automatic keywords "
            f"(default: {DEFAULT_KEYWORD_QUEUE_LIMIT})"
        ),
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


def run_crawl_command(arguments: argparse.Namespace) -> int:
    configure_logging(arguments.log_level)
    if arguments.auto_keywords and not arguments.keywords:
        Logger.error("Automatic keyword mode requires at least one --keyword seed.")
        return 1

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
                auto_keywords=arguments.auto_keywords,
                keyword_queue_limit=arguments.keyword_queue_limit,
                tokenizer_vocabulary=arguments.tokenizer_vocabulary,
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
