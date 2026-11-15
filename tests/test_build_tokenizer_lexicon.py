from pathlib import Path
from typing import Self

import pytest

from cli import tokenizer as tokenizer_module
from cli.tokenizer import build_lexicon, download_tokenizer_vocabulary
from search.tokenizer.map_loader import MapLoader
from search.tokenizer.tokenizer import Tokenizer


def test_build_lexicon_writes_unique_words_for_map_loader(tmp_path: Path) -> None:
    source = tmp_path / "source.tsv"
    destination = tmp_path / "vocabulary.txt"
    source.write_text(
        "ciyu\t圖書館\t1\ntushuguan\t圖書館\t2\nxuexiao\t學校\t3\n",
        encoding="utf-8",
    )

    assert build_lexicon(source, destination) == 2

    vocabulary = MapLoader(destination)
    assert vocabulary.mp == {"圖書館", "學校"}
    assert vocabulary.max_length == 3


def test_download_tokenizer_vocabulary_downloads_and_converts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeResponse:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            pass

        def read(self) -> bytes:
            return "ciyu\t圖書館\t1\nxuexiao\t學校\t2\n".encode()

    monkeypatch.setattr(
        tokenizer_module, "urlopen", lambda *args, **kwargs: FakeResponse()
    )
    download_path = tmp_path / "cache" / "source.tsv"
    output_path = tmp_path / "data" / "vocabulary.txt"

    assert (
        download_tokenizer_vocabulary(
            "https://example.test/dictionary.tsv",
            download_path,
            output_path,
        )
        == 2
    )
    assert download_path.exists()
    assert MapLoader(output_path).mp == {"圖書館", "學校"}


def test_tokenizer_segments_text_with_downloaded_vocabulary(tmp_path: Path) -> None:
    source = tmp_path / "source.tsv"
    vocabulary_path = tmp_path / "vocabulary.txt"
    source.write_text(
        "qinghua\t清華\t1\n"
        "daxue\t大學\t2\n"
        "qinghuadaxue\t清華大學\t3\n"
        "tushuguan\t圖書館\t4\n",
        encoding="utf-8",
    )
    build_lexicon(source, vocabulary_path)

    vocabulary = MapLoader(vocabulary_path)
    tokenizer = Tokenizer(vocabulary.mp, vocabulary.max_length)

    assert tokenizer.tokenize("清華大學圖書館") == ["清華大學", "圖書館"]
