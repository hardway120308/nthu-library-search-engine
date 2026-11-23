import pytest

from search.search_engine import SearchEngine
from search.tokenizer import Tokenizer


def test_search_engine_tokenizes_documents_and_ranks_matching_documents() -> None:
    tokenizer = Tokenizer({"清華", "大學", "圖書館", "國立"}, max_length=3)
    engine = SearchEngine(
        ["清華大學圖書館", "清華大學", "國立大學"],
        tokenizer,
    )

    results = engine.search("清華圖書館")

    assert engine.tokenized_documents == [
        ["清華", "大學", "圖書館"],
        ["清華", "大學"],
        ["國立", "大學"],
    ]
    assert results[0] == (0, pytest.approx(1.0))
    assert results[1][0] == 1
    assert results[0][1] > results[1][1]


def test_search_engine_ignores_english_case() -> None:
    tokenizer = Tokenizer(set(), max_length=1)
    engine = SearchEngine(["Machine Learning", "Data Science"], tokenizer)

    assert engine.tokenized_documents == [
        ["machine", "learning"],
        ["data", "science"],
    ]
    assert engine.search("mACHINE") == [(0, pytest.approx(0.7071067811865475))]
