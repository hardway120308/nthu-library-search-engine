import math

import pytest

from search.bm25 import BM25


def test_bm25_uses_document_frequency_and_length_normalized_term_frequency() -> None:
    scorer = BM25(
        [
            ["term", "noise"],
            ["term", "term"],
            ["other"],
        ]
    )

    scores = dict(scorer.search(["term"]))
    inverse_document_frequency = math.log1p((3 - 2 + 0.5) / (2 + 0.5))
    average_document_length = 5 / 3

    for index, term_frequency in ((0, 1), (1, 2)):
        expected = (
            inverse_document_frequency
            * term_frequency
            * 2.5
            / (term_frequency + 1.5 * (1 - 0.75 + 0.75 * 2 / average_document_length))
        )
        assert scores[index] == pytest.approx(expected)

    assert scores[1] > scores[0]


def test_bm25_penalizes_longer_documents_with_same_term_frequency() -> None:
    scorer = BM25(
        [
            ["term"],
            ["term", "noise", "extra", "words"],
            ["other"],
        ]
    )

    scores = dict(scorer.search(["term"]))

    assert scores[0] > scores[1]


def test_bm25_counts_repeated_query_terms() -> None:
    scorer = BM25([["term"], ["other"]])

    scores = dict(scorer.search(["term", "term"]))

    assert scores[0] == pytest.approx(2 * math.log(2))
