from pathlib import Path

from cli.tokenizer import build_lexicon
from search.tokenizer.map_loader import MapLoader


def test_build_lexicon_writes_unique_words_for_map_loader(tmp_path: Path) -> None:
    source = tmp_path / "source.tsv"
    destination = tmp_path / "vocabulary.txt"
    source.write_text(
        "ciyu\t圖書館\t1\n"
        "tushuguan\t圖書館\t2\n"
        "xuexiao\t學校\t3\n",
        encoding="utf-8",
    )

    assert build_lexicon(source, destination) == 2

    vocabulary = MapLoader(destination)
    assert vocabulary.mp == {"圖書館", "學校"}
    assert vocabulary.max_length == 3
