import csv
import json
import logging
from pathlib import Path

import pytest

from benchmark.main import _log_progress
from benchmark.metrics import (
    compare_latencies,
    generate_workload,
    summarize_index,
    summarize_latencies,
    write_reports,
)
from search.inverted_index.inverted_index import InvertedIndex


def test_generate_workload_is_seeded_and_repeats_when_query_count_exceeds_terms() -> (
    None
):
    index = InvertedIndex(
        [
            ("1", ["alpha", "beta"]),
            ("2", ["beta", "gamma"]),
        ]
    )

    first = generate_workload(index, count=5, seed=7)
    second = generate_workload(index, count=5, seed=7)

    assert first == second
    assert len(first) == 5
    assert set(first) == {"alpha", "beta", "gamma"}


def test_generate_workload_rejects_empty_index() -> None:
    with pytest.raises(ValueError, match="empty search index"):
        generate_workload(InvertedIndex([]))


def test_log_progress_reports_first_periodic_and_final_updates(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger="benchmark"):
        _log_progress("Local browser UI", 1, 250)
        _log_progress("Local browser UI", 99, 250)
        _log_progress("Local browser UI", 100, 250)
        _log_progress("Local browser UI", 250, 250)

    assert [record.message for record in caplog.records] == [
        "Local browser UI progress: 1/250",
        "Local browser UI progress: 100/250",
        "Local browser UI progress: 250/250",
    ]


def test_summarize_index_counts_unique_terms_and_postings() -> None:
    index = InvertedIndex([("1", ["one", "two"]), ("2", ["two"])])

    assert summarize_index(index) == {
        "unique_terms": 2,
        "postings": 3,
        "average_postings_per_term": 1.5,
    }


def test_summarize_latencies_reports_percentiles_and_rejects_invalid_values() -> None:
    assert summarize_latencies([0.1, 0.2, 0.3]) == {
        "count": 3,
        "mean_seconds": pytest.approx(0.2),
        "median_seconds": 0.2,
        "p95_seconds": 0.3,
        "max_seconds": 0.3,
    }
    with pytest.raises(ValueError, match="finite and non-negative"):
        summarize_latencies([-0.1])


def test_compare_latencies_reports_speedup_and_handles_missing_values() -> None:
    baseline = summarize_latencies([0.3, 0.6, 0.9])
    local = summarize_latencies([0.1, 0.2, 0.3])

    assert compare_latencies(baseline, local) == {
        "mean_speedup": pytest.approx(3.0),
        "median_speedup": pytest.approx(3.0),
        "max_speedup": pytest.approx(3.0),
    }
    assert compare_latencies(summarize_latencies([]), local) == {
        "mean_speedup": None,
        "median_speedup": None,
        "max_speedup": None,
    }


def test_write_reports_persists_machine_and_human_readable_outputs(
    tmp_path: Path,
) -> None:
    report = {
        "configuration": {
            "database_path": "data/library.db",
            "query_count": 1,
            "seed": 3,
        },
        "system": {"book_count": 1},
        "measurements": {
            "api": {
                "status": "ok",
                "latency": summarize_latencies([0.01]),
            }
        },
        "startup": {},
        "notes": [],
    }

    json_path, csv_path, markdown_path, workload_path = write_reports(
        tmp_path,
        report,
        ["query"],
        [
            {
                "scenario": "api",
                "query_index": 0,
                "query": "query",
                "latency_seconds": 0.01,
                "status": "ok",
            }
        ],
    )

    assert (
        json.loads(json_path.read_text(encoding="utf-8"))["system"]["book_count"] == 1
    )
    with csv_path.open(encoding="utf-8", newline="") as file:
        assert next(iter(csv.DictReader(file)))["scenario"] == "api"
    assert "| api | ok | 1 |" in markdown_path.read_text(encoding="utf-8")
    assert workload_path.read_text(encoding="utf-8") == "query\n"
