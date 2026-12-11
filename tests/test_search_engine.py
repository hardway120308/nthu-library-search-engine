import math

import pytest

from search.bm25 import BM25
from search.search_document import SearchDocument, SearchField
from search.search_engine import SearchEngine
from search.tokenizer import Tokenizer


def test_search_engine_tokenizes_documents_and_ranks_matching_documents() -> None:
    tokenizer = Tokenizer({"清華", "大學", "圖書館", "國立"}, max_length=3)
    engine = SearchEngine(
        [
            SearchDocument(title="清華大學圖書館"),
            SearchDocument(title="清華大學"),
            SearchDocument(title="國立大學"),
        ],
        tokenizer,
    )

    results = engine.search("清華圖書館")

    assert engine.tokenized_documents == [
        ["清華", "大學", "圖書館"],
        ["清華", "大學"],
        ["國立", "大學"],
    ]
    assert results[0][0] == 0
    assert results[0][1] > 0
    assert results[1][0] == 1
    assert results[0][1] > results[1][1]


def test_search_engine_ignores_english_case() -> None:
    tokenizer = Tokenizer(set(), max_length=1)
    engine = SearchEngine(
        [
            SearchDocument(title="Machine Learning"),
            SearchDocument(title="Data Science"),
        ],
        tokenizer,
    )

    assert engine.tokenized_documents == [
        ["machine", "learning"],
        ["data", "science"],
    ]
    assert engine.search("mACHINE") == [(0, pytest.approx(math.log(2)))]


def test_search_engine_filters_by_bm25_threshold() -> None:
    tokenizer = Tokenizer(set(), max_length=1)
    engine = SearchEngine(
        [
            SearchDocument(title="Machine Learning"),
            SearchDocument(title="Data Science"),
        ],
        tokenizer,
    )

    assert engine.search("machine", threshold=0.8) == []
    assert engine.search("machine", threshold=0.6) == [(0, pytest.approx(math.log(2)))]

    assert engine.search("machine machine", threshold=1.0) == [
        (0, pytest.approx(2 * math.log(2)))
    ]


@pytest.mark.parametrize("threshold", [-0.1, float("inf"), float("nan")])
def test_search_engine_rejects_invalid_bm25_threshold(threshold: float) -> None:
    engine = SearchEngine(
        [SearchDocument(title="Machine Learning")],
        Tokenizer(set(), max_length=1),
    )

    with pytest.raises(
        ValueError,
        match="threshold must be a finite non-negative number",
    ):
        engine.search("machine", threshold=threshold)


def test_search_engine_unions_field_tokens_and_preserves_legacy_bm25_scores() -> None:
    tokenizer = Tokenizer(set(), max_length=1)
    documents = [
        SearchDocument(
            title="database",
            authors="database",
            subjects="catalog",
            summary="index",
            publisher="press",
            language="en",
            isbn="isbn-0",
        ),
        SearchDocument(
            title="python",
            authors="Grace",
            subjects="catalog",
            summary="database",
            publisher="press",
            language="en",
            isbn="isbn-1",
        ),
    ]
    field_weights: dict[SearchField, int] = {
        "title": 3,
        "authors": 2,
        "subjects": 2,
        "summary": 1,
        "publisher": 1,
        "language": 1,
        "isbn": 1,
    }
    legacy_documents = [
        "database database database database database catalog catalog index press en isbn-0",
        "python python python Grace Grace catalog catalog database press en isbn-1",
    ]
    engine = SearchEngine(
        documents,
        tokenizer,
        field_weights=field_weights,
    )

    expected_scorer = BM25(
        [tokenizer.tokenize(document) for document in legacy_documents]
    )
    expected_scores = expected_scorer.search(tokenizer.tokenize("database"))

    assert engine.index.table["database"] == ["0", "1"]
    assert engine.tokenized_documents == [
        tokenizer.tokenize(document) for document in legacy_documents
    ]
    assert engine.search("database") == expected_scores
