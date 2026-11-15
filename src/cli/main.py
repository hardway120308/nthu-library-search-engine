"""Command-line interface for the NTHU library search engine."""

import argparse
import logging
from pathlib import Path

from cli.scraper import (
    add_scraper_commands,
    run_crawl_command,
    run_update_details_command,
)
from cli.tokenizer import (
    CASSOTIS_TRADITIONAL_DICTIONARY_URL,
    download_tokenizer_vocabulary,
)

Logger = logging.getLogger(__name__)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nthu-library-search-engine",
        description="NTHU library search engine command-line interface.",
    )
    subparsers = parser.add_subparsers(dest="command")
    add_scraper_commands(subparsers)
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
