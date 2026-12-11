"""CLI command for database-backed book search."""

import argparse
import logging
import sqlite3
from pathlib import Path

from database.connection import DatabaseConnection
from database.repository import BookRepository
from search.service import BookSearchService
from search.tokenizer import Tokenizer
from search.tokenizer.map_loader import MapLoader

Logger = logging.getLogger(__name__)


def add_search_command(subparsers: argparse._SubParsersAction) -> None:
    """Register the database search command."""
    search_parser = subparsers.add_parser(
        "search",
        help="search books in a SQLite database",
    )
    search_parser.add_argument(
        "query",
        help="keyword or phrase to search",
    )
    search_parser.add_argument(
        "--database",
        type=Path,
        required=True,
        help="SQLite database containing book details",
    )
    search_parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="maximum number of results to print (default: 10)",
    )
    search_parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="minimum non-negative BM25F score (no fixed upper bound)",
    )
    search_parser.add_argument(
        "--tokenizer-vocabulary",
        type=Path,
        default=Path("data/tokenizer/cassotis_tc.txt"),
        help="tokenizer vocabulary file",
    )


def run_search_command(arguments: argparse.Namespace) -> int:
    """Search the database and print ranked results."""
    try:
        vocabulary = MapLoader(arguments.tokenizer_vocabulary)
        tokenizer = Tokenizer(vocabulary.mp, vocabulary.max_length)
        repository = BookRepository(DatabaseConnection(arguments.database))
        service = BookSearchService(repository, tokenizer)
        results = service.search(
            arguments.query,
            limit=arguments.limit,
            threshold=arguments.threshold,
        )
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
        Logger.error("Search failed: %s", error)
        return 1

    if not results:
        print("No matching books found.")
        return 0

    for rank, result in enumerate(results, start=1):
        print(
            f"{rank}. {result.book.title} "
            f"[score={result.score:.6f}, source_id={result.book.source_id}]"
        )
    return 0
