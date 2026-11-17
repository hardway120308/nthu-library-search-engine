"""Command-line interface for the NTHU library search engine."""

import argparse

from cli.scraper import (
    add_scraper_commands,
    run_crawl_command,
    run_update_details_command,
)
from cli.search import add_search_command, run_search_command
from cli.tokenizer import (
    add_tokenizer_commands,
    run_download_tokenizer_vocabulary_command,
)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nthu-library-search-engine",
        description="NTHU library search engine command-line interface.",
    )
    subparsers = parser.add_subparsers(dest="command")
    add_scraper_commands(subparsers)
    add_search_command(subparsers)
    add_tokenizer_commands(subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_argument_parser()
    arguments = parser.parse_args(argv)
    if arguments.command == "crawl":
        return run_crawl_command(arguments)
    if arguments.command == "update-details":
        return run_update_details_command(arguments)
    if arguments.command == "search":
        return run_search_command(arguments)
    if arguments.command == "download-tokenizer-vocabulary":
        return run_download_tokenizer_vocabulary_command(arguments)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
