"""Deterministic workloads and report formatting for search benchmarks."""

from __future__ import annotations

import csv
import json
import math
import random
from pathlib import Path
from statistics import mean, median
from typing import Any

from search.inverted_index.inverted_index import InvertedIndex


def generate_workload(
    index: InvertedIndex,
    count: int = 1000,
    seed: int = 42,
    *,
    max_postings: int = 100,
) -> list[str]:
    """Choose repeatable, reasonably selective indexed terms as search queries."""
    if count < 1:
        raise ValueError("count must be at least 1")
    if max_postings < 1:
        raise ValueError("max_postings must be at least 1")

    terms = sorted(
        term
        for term, postings in index.table.items()
        if term.strip() and len(postings) <= max_postings
    )
    if not terms:
        terms = sorted(term for term in index.table if term.strip())
    if not terms:
        raise ValueError("cannot generate a workload from an empty search index")

    generator = random.Random(seed)
    selected_count = min(count, len(terms))
    workload = generator.sample(terms, selected_count)
    if selected_count < count:
        workload.extend(generator.choices(terms, k=count - selected_count))
    return workload


def summarize_index(index: InvertedIndex) -> dict[str, int | float]:
    """Return unique-term, posting-count, and average-posting metrics."""
    term_count = len(index.table)
    posting_count = sum(len(postings) for postings in index.table.values())
    return {
        "unique_terms": term_count,
        "postings": posting_count,
        "average_postings_per_term": posting_count / term_count if term_count else 0.0,
    }


def summarize_latencies(samples: list[float]) -> dict[str, int | float | None]:
    """Summarize non-negative durations in seconds."""
    if any(not math.isfinite(sample) or sample < 0 for sample in samples):
        raise ValueError("latency samples must be finite and non-negative")
    if not samples:
        return {
            "count": 0,
            "mean_seconds": None,
            "median_seconds": None,
            "p95_seconds": None,
            "max_seconds": None,
        }

    ordered = sorted(samples)
    p95_index = math.ceil(0.95 * len(ordered)) - 1
    return {
        "count": len(ordered),
        "mean_seconds": mean(ordered),
        "median_seconds": median(ordered),
        "p95_seconds": ordered[p95_index],
        "max_seconds": ordered[-1],
    }


def compare_latencies(
    reference: dict[str, int | float | None],
    candidate: dict[str, int | float | None],
) -> dict[str, float | None]:
    """Return reference-to-candidate speedup ratios for common percentiles."""
    ratios: dict[str, float | None] = {}
    for metric in ("mean_seconds", "median_seconds", "max_seconds"):
        reference_value = reference.get(metric)
        candidate_value = candidate.get(metric)
        ratios[f"{metric.removesuffix('_seconds')}_speedup"] = (
            reference_value / candidate_value
            if reference_value is not None
            and candidate_value is not None
            and candidate_value > 0
            else None
        )
    return ratios


def write_reports(
    output_dir: Path,
    report: dict[str, Any],
    workload: list[str],
    latency_rows: list[dict[str, Any]],
) -> tuple[Path, Path, Path, Path]:
    """Write JSON, CSV, Markdown, and the exact generated query workload."""
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "results.json"
    csv_path = output_dir / "latencies.csv"
    markdown_path = output_dir / "report.md"
    workload_path = output_dir / "workload.txt"

    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=(
                "scenario",
                "query_index",
                "query",
                "latency_seconds",
                "status",
            ),
        )
        writer.writeheader()
        writer.writerows(latency_rows)
    markdown_path.write_text(_format_markdown(report), encoding="utf-8")
    workload_path.write_text("\n".join(workload) + "\n", encoding="utf-8")
    return json_path, csv_path, markdown_path, workload_path


def _format_markdown(report: dict[str, Any]) -> str:
    config = report.get("configuration", {})
    system = report.get("system", {})
    lines = [
        "# Search benchmark",
        "",
        f"- Generated: {report.get('generated_at', 'unknown')}",
        f"- Database: `{config.get('database_path', 'unknown')}`",
        f"- Workload: {config.get('query_count', 0)} queries (seed {config.get('seed', 'unknown')})",
        f"- Workload SHA-256: `{config.get('workload_sha256', 'unknown')}`",
        "",
        "## Catalog and index",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for label, key in (
        ("Books", "book_count"),
        ("SQLite database size (MiB)", "database_size_mib"),
        ("Unique indexed terms", "unique_terms"),
        ("Postings", "postings"),
        ("Average postings per term", "average_postings_per_term"),
    ):
        lines.append(f"| {label} | {_format_value(system.get(key))} |")

    lines.extend(
        [
            "",
            "## Latency",
            "",
            "| Scenario | Status | Samples | Mean (s) | Median (s) | P95 (s) | Max (s) |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    measurements = report.get("measurements", {})
    for name, measurement in measurements.items():
        latency = measurement.get("latency", {})
        lines.append(
            "| "
            + " | ".join(
                (
                    name,
                    str(measurement.get("status", "unknown")),
                    _format_value(latency.get("count")),
                    _format_value(latency.get("mean_seconds")),
                    _format_value(latency.get("median_seconds")),
                    _format_value(latency.get("p95_seconds")),
                    _format_value(latency.get("max_seconds")),
                )
            )
            + " |"
        )
        error = measurement.get("error")
        if error:
            lines.append(f"\n> `{name}`: {error}\n")

    comparisons = report.get("comparisons", {})
    if comparisons:
        lines.extend(
            [
                "",
                "## Relative speedup",
                "",
                "| Comparison | Mean | Median | Max |",
                "| --- | ---: | ---: | ---: |",
            ]
        )
        for name, comparison in comparisons.items():
            lines.append(
                f"| {name} | "
                f"{_format_speedup(comparison.get('mean_speedup'))} | "
                f"{_format_speedup(comparison.get('median_speedup'))} | "
                f"{_format_speedup(comparison.get('max_speedup'))} |"
            )

    lines.extend(
        [
            "",
            "## Startup and process memory",
            "",
            "| Metric | Value |",
            "| --- | ---: |",
        ]
    )
    startup = report.get("startup", {})
    for key, label in (
        ("tokenizer_load_seconds", "Tokenizer load (s)"),
        ("service_build_seconds", "Search service build (s)"),
        ("backend_cold_start_seconds", "Backend cold start (s)"),
        ("backend_rss_mib", "Backend RSS (MiB)"),
        ("static_server_rss_mib", "Static server RSS (MiB)"),
        ("total_process_rss_mib", "Backend + static server RSS (MiB)"),
        ("warm_cache_seconds", "Warm API request (s)"),
        ("change_detection_rebuild_seconds", "Request after SQLite change (s)"),
        ("change_detection_verified", "SQLite change detection verified"),
    ):
        lines.append(f"| {label} | {_format_value(startup.get(key))} |")

    notes = report.get("notes", [])
    if notes:
        lines.extend(["", "## Notes", ""])
        lines.extend(f"- {note}" for note in notes)
    lines.append("")
    return "\n".join(lines)


def _format_value(value: Any) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value)


def _format_speedup(value: float | None) -> str:
    return f"{value:.2f}x" if value is not None else "N/A"
