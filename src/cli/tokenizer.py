"""Download and prepare tokenizer vocabulary data."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from urllib.request import urlopen

Logger = logging.getLogger(__name__)
CASSOTIS_TRADITIONAL_DICTIONARY_URL = (
    "https://raw.githubusercontent.com/shenmin/cassotis-lexicon/master/"
    "data/generated/dict_clean_tc.txt"
)


def add_tokenizer_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register tokenizer-related CLI commands."""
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


def build_lexicon(source: Path, destination: Path, word_column: int = 1) -> int:
    words: set[str] = set()
    with source.open(encoding="utf-8") as input_file:
        for line_number, line in enumerate(input_file, start=1):
            fields = line.rstrip("\n").split("\t")
            if len(fields) <= word_column:
                raise ValueError(
                    f"{source}:{line_number}: expected column {word_column}"
                )

            word = fields[word_column].strip()
            if word and "," in word:
                raise ValueError(
                    f"{source}:{line_number}: word contains MapLoader separator ','"
                )
            if word:
                words.add(word)

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(",".join(sorted(words)), encoding="utf-8")
    return len(words)


def download_tokenizer_vocabulary(
    source_url: str,
    download_path: Path,
    output_path: Path,
) -> int:
    download_path.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(source_url, timeout=30) as response:
        download_path.write_bytes(response.read())
    return build_lexicon(download_path, output_path)


def run_download_tokenizer_vocabulary_command(arguments: argparse.Namespace) -> int:
    """Run the tokenizer vocabulary download command."""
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
