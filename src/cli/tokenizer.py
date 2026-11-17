"""Download and prepare tokenizer vocabulary data."""

from __future__ import annotations

from pathlib import Path
from urllib.request import urlopen

CASSOTIS_TRADITIONAL_DICTIONARY_URL = (
    "https://raw.githubusercontent.com/shenmin/cassotis-lexicon/master/"
    "data/generated/dict_clean_tc.txt"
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
