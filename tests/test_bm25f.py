import math

import pytest

from search.bm25f import BM25F
from search.search_document import SearchField


def test_bm25f_applies_field_weights_before_term_frequency_saturation() -> None:
    scorer = BM25F(
        [
            {"title": ["term"], "summary": []},
            {"title": [], "summary": ["term"]},
            {"title": ["other"], "summary": ["other"]},
        ]
    )
    keyword_weights: dict[SearchField, float] = {
        "title": 2.5,
        "summary": 0.5,
    }
    subject_weights: dict[SearchField, float] = {
        "title": 1.0,
        "summary": 2.5,
    }

    keyword_scores = dict(scorer.search(["term"], keyword_weights))
    subject_scores = dict(scorer.search(["term"], subject_weights))

    assert keyword_scores[0] > keyword_scores[1]
    assert subject_scores[1] > subject_scores[0]
    assert keyword_scores[0] == pytest.approx(
        math.log1p((3 - 2 + 0.5) / (2 + 0.5))
        * (2.5 / (0.25 + 0.75 * 1.5))
        * 2.5
        / (2.5 / (0.25 + 0.75 * 1.5) + 1.5)
    )


def test_bm25f_long_summary_does_not_normalize_title_length() -> None:
    scorer = BM25F(
        [
            {"title": ["term"], "summary": ["other"]},
            {"title": ["term"], "summary": ["other"] * 100},
            {"title": ["other"], "summary": ["other"]},
        ]
    )
    weights: dict[SearchField, float] = {"title": 1.0, "summary": 1.0}

    scores = dict(scorer.search(["term"], weights))

    assert scores[0] == pytest.approx(scores[1])


def test_bm25f_handles_empty_fields_and_repeated_query_terms() -> None:
    scorer = BM25F(
        [
            {"title": ["term"], "summary": []},
            {"title": [], "summary": []},
            {"title": ["other"], "summary": []},
        ]
    )
    weights: dict[SearchField, float] = {"title": 2.0, "summary": 0.5}

    single_term = dict(scorer.search(["term"], weights))
    repeated_term = dict(scorer.search(["term", "term"], weights))

    assert math.isfinite(single_term[0])
    assert repeated_term[0] == pytest.approx(2 * single_term[0])


def test_bm25f_scores_only_candidates_without_changing_results() -> None:
    scorer = BM25F(
        [
            {"title": ["term"], "summary": ["other"]},
            {"title": ["term"], "summary": []},
            {"title": ["term"], "summary": []},
            {"title": ["unrelated"], "summary": []},
        ]
    )
    weights: dict[SearchField, float] = {"title": 2.0, "summary": 0.5}
    candidates = {2, 1, 3}

    full_scan_results = scorer.search(["term"], weights)
    expected = [result for result in full_scan_results if result[0] in candidates]

    actual = scorer.search(["term"], weights, candidate_indexes=candidates)

    assert actual == expected
    assert [index for index, _ in actual] == [1, 2]
    assert actual[0][1] == actual[1][1]


@pytest.mark.parametrize("weight", [-0.1, float("inf"), float("nan")])
def test_bm25f_rejects_invalid_field_weights(weight: float) -> None:
    scorer = BM25F([{"title": ["term"]}])

    with pytest.raises(
        ValueError, match="field weights must be finite and non-negative"
    ):
        scorer.search(["term"], {"title": weight})
