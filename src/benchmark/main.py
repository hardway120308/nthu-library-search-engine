"""Command-line runner for the reproducible library search benchmark."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import logging
import math
import os
import platform
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, BinaryIO
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import urlopen

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

from database.connection import DatabaseConnection
from database.repository import BookRepository
from scraper.fetcher import SearchListFetcher
from search.service import BookSearchService
from search.tokenizer import Tokenizer
from search.tokenizer.map_loader import MapLoader

from .metrics import (
    compare_latencies,
    generate_workload,
    summarize_index,
    summarize_latencies,
    write_reports,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATABASE = PROJECT_ROOT / "data/library.db"
DEFAULT_OUTPUT = PROJECT_ROOT / "benchmark/results"
TOKENIZER_PATH = PROJECT_ROOT / "data/tokenizer/cassotis_tc.txt"
API_HOST = "127.0.0.1"
API_PORT = 8000
STATIC_PORT = 5500
LOGGER = logging.getLogger("benchmark")


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="benchmark",
        description="Measure local library search performance and system scale.",
    )
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--queries", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--include-catalog",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="measure the live NTHU Primo catalog (use --no-include-catalog to skip)",
    )
    parser.add_argument(
        "--catalog-delay-seconds",
        type=float,
        default=1.0,
        help="minimum pause between live catalog queries (default: 1 second)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_argument_parser().parse_args(argv)
    if arguments.queries < 1:
        raise SystemExit("--queries must be at least 1")
    if arguments.catalog_delay_seconds < 0:
        raise SystemExit("--catalog-delay-seconds must be non-negative")
    if not math.isfinite(arguments.catalog_delay_seconds):
        raise SystemExit("--catalog-delay-seconds must be finite")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        stream=sys.stdout,
        force=True,
    )
    database_path = _resolve_from_root(arguments.database)
    output_dir = _resolve_from_root(arguments.output)
    LOGGER.info(
        "Starting benchmark: %d queries, seed=%d, live catalog=%s",
        arguments.queries,
        arguments.seed,
        "enabled" if arguments.include_catalog else "disabled",
    )
    if not database_path.is_file():
        raise SystemExit(f"SQLite database not found: {database_path}")
    if not TOKENIZER_PATH.is_file():
        raise SystemExit(f"Tokenizer vocabulary not found: {TOKENIZER_PATH}")

    source_database_path = database_path
    snapshot_directory = tempfile.TemporaryDirectory(
        prefix="nthu-library-benchmark-snapshot-"
    )
    database_path = Path(snapshot_directory.name) / "source.db"
    LOGGER.info("Creating a consistent SQLite snapshot from %s", source_database_path)
    _backup_database(source_database_path, database_path)
    LOGGER.info("Source snapshot ready")

    LOGGER.info("Loading tokenizer vocabulary from %s", TOKENIZER_PATH)
    tokenizer_started = time.perf_counter()
    vocabulary = MapLoader(TOKENIZER_PATH)
    tokenizer = Tokenizer(vocabulary.mp, vocabulary.max_length)
    tokenizer_load_seconds = time.perf_counter() - tokenizer_started
    LOGGER.info(
        "Tokenizer ready: %d vocabulary terms in %.3f s",
        len(vocabulary.mp),
        tokenizer_load_seconds,
    )

    LOGGER.info("Building search service and in-memory index from %s", database_path)
    service_started = time.perf_counter()
    service = BookSearchService(
        BookRepository(DatabaseConnection(database_path)),
        tokenizer,
    )
    service_build_seconds = time.perf_counter() - service_started

    index_stats = summarize_index(service.search_engine.index)
    LOGGER.info(
        "Search index ready: %d books, %d terms, %d postings in %.3f s",
        len(service.books),
        index_stats["unique_terms"],
        index_stats["postings"],
        service_build_seconds,
    )
    queries = generate_workload(
        service.search_engine.index,
        count=arguments.queries,
        seed=arguments.seed,
    )
    system_stats = _read_database_stats(database_path)
    system_stats.update(index_stats)
    LOGGER.info("Generated %d deterministic queries", len(queries))

    measurements: dict[str, dict[str, Any]] = {}
    latency_rows: list[dict[str, Any]] = []
    LOGGER.info("Measuring warm in-process search")
    direct_latencies = _measure_service(service, queries, latency_rows)
    measurements["in_process_search"] = _measurement(direct_latencies)
    LOGGER.info("Measuring one cold CLI search invocation")
    measurements["cli_process"] = _measure_cli(database_path, queries[0], latency_rows)

    startup: dict[str, Any] = {
        "tokenizer_load_seconds": tokenizer_load_seconds,
        "service_build_seconds": service_build_seconds,
        "backend_cold_start_seconds": None,
        "backend_rss_mib": None,
        "static_server_rss_mib": None,
        "total_process_rss_mib": None,
        "warm_cache_seconds": None,
        "change_detection_rebuild_seconds": None,
        "change_detection_verified": False,
    }
    notes: list[str] = [
        "The CLI process metric is one cold, one-query invocation; it is not part of the 1,000-query warm-service comparison.",
        "Cold API startup and database change detection use a temporary SQLite backup; the source catalog is not modified.",
    ]
    if not arguments.include_catalog:
        measurements["catalog_dom"] = _measurement([], status="skipped")
        notes.append(
            "Live NTHU Primo measurement was not requested. Run with --include-catalog to send the same queries sequentially, with the configured delay."
        )

    processes: list[subprocess.Popen[bytes]] = []
    log_files: list[BinaryIO] = []
    with tempfile.TemporaryDirectory(prefix="nthu-library-benchmark-") as temp_dir:
        isolated_database = Path(temp_dir) / "library.db"
        LOGGER.info("Creating an isolated SQLite backup for API/startup checks")
        _backup_database(database_path, isolated_database)
        LOGGER.info("SQLite backup ready; starting local API on port %d", API_PORT)
        try:
            _ensure_port_available(API_HOST, API_PORT)
            _ensure_port_available(API_HOST, STATIC_PORT)
            api_process, api_log, startup["backend_cold_start_seconds"] = _launch_api(
                isolated_database, Path(temp_dir)
            )
            processes.append(api_process)
            log_files.append(api_log)
            LOGGER.info(
                "API ready in %.3f s; measuring %d HTTP searches",
                startup["backend_cold_start_seconds"],
                len(queries),
            )
            startup["backend_rss_mib"] = _read_process_rss_mib(api_process.pid)
            measurements["api_http"], api_rows = _measure_api(
                queries,
                f"http://{API_HOST}:{API_PORT}/api/search",
            )
            latency_rows.extend(api_rows)
            LOGGER.info("Measuring warm API response and SQLite change detection")
            warm_query = queries[0]
            startup["warm_cache_seconds"] = _measure_one_api_query(
                f"http://{API_HOST}:{API_PORT}/api/search",
                warm_query,
            )
            (
                startup["change_detection_rebuild_seconds"],
                startup["change_detection_verified"],
            ) = _measure_change_detection(
                isolated_database,
                f"http://{API_HOST}:{API_PORT}/api/search",
            )
            if not startup["change_detection_verified"]:
                notes.append(
                    "SQLite data-version change did not return the benchmark probe document."
                )
            LOGGER.info(
                "SQLite change detection %s; rebuild request %.3f s",
                "verified" if startup["change_detection_verified"] else "not verified",
                startup["change_detection_rebuild_seconds"] or 0.0,
            )
            LOGGER.info("Starting local static server on port %d", STATIC_PORT)
            static_process, static_log, _ = _launch_static_server(Path(temp_dir))
            processes.append(static_process)
            log_files.append(static_log)
            startup["static_server_rss_mib"] = _read_process_rss_mib(static_process.pid)
            rss_values = (
                startup["backend_rss_mib"],
                startup["static_server_rss_mib"],
            )
            if all(value is not None for value in rss_values):
                startup["total_process_rss_mib"] = sum(rss_values)
            LOGGER.info("Starting Playwright browser measurements")
            browser_measurements = asyncio.run(
                _measure_browser_paths(
                    queries,
                    include_catalog=arguments.include_catalog,
                    catalog_delay_seconds=arguments.catalog_delay_seconds,
                )
            )
            for name, result in browser_measurements.items():
                measurements[name] = result["measurement"]
                latency_rows.extend(result["rows"])
                LOGGER.info(
                    "%s measurement %s (%d samples)",
                    name,
                    result["measurement"]["status"],
                    result["measurement"]["latency"]["count"],
                )
        except (OSError, RuntimeError, TimeoutError, URLError, ValueError) as error:
            LOGGER.error("Local server measurement failed: %s", error)
            notes.append(f"Local server measurement failed: {error}")
            measurements.setdefault(
                "api_http", _measurement([], status="error", error=str(error))
            )
            measurements.setdefault(
                "web_dom", _measurement([], status="error", error=str(error))
            )
            measurements.setdefault(
                "catalog_dom",
                _measurement(
                    [],
                    status="skipped" if not arguments.include_catalog else "error",
                    error=str(error) if arguments.include_catalog else None,
                ),
            )
        finally:
            for process in processes:
                _stop_process(process)
            for log_file in log_files:
                log_file.close()

    if "web_dom" not in measurements:
        measurements["web_dom"] = _measurement([], status="error")
    if "catalog_dom" not in measurements:
        measurements["catalog_dom"] = _measurement([], status="skipped")

    comparisons: dict[str, dict[str, float | None]] = {}
    if (
        measurements["catalog_dom"]["status"] == "ok"
        and measurements["web_dom"]["status"] == "ok"
    ):
        comparisons["NTHU Primo / local DOM"] = compare_latencies(
            measurements["catalog_dom"]["latency"],
            measurements["web_dom"]["latency"],
        )

    workload_hash = hashlib.sha256("\n".join(queries).encode("utf-8")).hexdigest()
    report: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "configuration": {
            "database_path": str(source_database_path),
            "query_count": len(queries),
            "seed": arguments.seed,
            "include_catalog": arguments.include_catalog,
            "catalog_delay_seconds": arguments.catalog_delay_seconds,
            "workload_sha256": workload_hash,
        },
        "system": system_stats,
        "startup": startup,
        "measurements": measurements,
        "comparisons": comparisons,
        "environment": {
            "platform": platform.platform(),
            "python": sys.version.split()[0],
            "sqlite": sqlite3.sqlite_version,
        },
        "notes": notes,
    }
    LOGGER.info("Writing benchmark reports to %s", output_dir)
    paths = write_reports(output_dir, report, queries, latency_rows)
    print(f"Benchmark report: {paths[2]}")
    print(f"Machine-readable results: {paths[0]}")
    print(f"Per-query latency samples: {paths[1]}")
    print(f"Reproducible workload: {paths[3]}")
    print(json.dumps({"system": system_stats, "startup": startup}, indent=2))
    for name, measurement in measurements.items():
        summary = measurement.get("latency", {})
        print(
            f"{name}: {measurement.get('status')} "
            f"mean={summary.get('mean_seconds')}s "
            f"median={summary.get('median_seconds')}s "
            f"max={summary.get('max_seconds')}s"
        )
    LOGGER.info("Benchmark complete")
    snapshot_directory.cleanup()
    return 0


def _resolve_from_root(path: Path) -> Path:
    return path.resolve() if path.is_absolute() else (PROJECT_ROOT / path).resolve()


def _read_database_stats(database_path: Path) -> dict[str, int | float]:
    with sqlite3.connect(database_path) as connection:
        row = connection.execute("SELECT COUNT(*) FROM books").fetchone()
    if row is None:
        raise RuntimeError("SQLite did not return the book count")
    return {
        "book_count": int(row[0]),
        "database_size_bytes": database_path.stat().st_size,
        "database_size_mib": database_path.stat().st_size / (1024 * 1024),
    }


def _measure_service(
    service: BookSearchService,
    queries: list[str],
    rows: list[dict[str, Any]],
) -> list[float]:
    samples: list[float] = []
    for query_index, query in enumerate(queries):
        started = time.perf_counter()
        service.search(query)
        elapsed = time.perf_counter() - started
        samples.append(elapsed)
        rows.append(_latency_row("in_process_search", query_index, query, elapsed))
        _log_progress("In-process search", query_index + 1, len(queries))
    return samples


def _measure_cli(
    database_path: Path,
    query: str,
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    environment = _child_environment()
    command = [
        sys.executable,
        "-m",
        "cli.main",
        "search",
        "--database",
        str(database_path),
        "--tokenizer-vocabulary",
        str(TOKENIZER_PATH),
        query,
    ]
    started = time.perf_counter()
    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            env=environment,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        LOGGER.error("CLI measurement failed: %s", error)
        return _measurement([], status="error", error=str(error))
    elapsed = time.perf_counter() - started
    status = "ok" if result.returncode == 0 else "error"
    cli_error = result.stderr.strip()[-1000:] if result.returncode else None
    if status == "ok":
        LOGGER.info("CLI process completed in %.3f s", elapsed)
    else:
        LOGGER.error(
            "CLI process exited with status %d: %s", result.returncode, cli_error
        )
    rows.append(_latency_row("cli_process", 0, query, elapsed, status=status))
    return _measurement(
        [elapsed] if status == "ok" else [],
        status=status,
        error=cli_error,
    )


def _measurement(
    samples: list[float],
    *,
    status: str = "ok",
    error: str | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {"status": status, "latency": summarize_latencies(samples)}
    if error:
        result["error"] = error
    return result


def _latency_row(
    scenario: str,
    query_index: int,
    query: str,
    elapsed: float,
    *,
    status: str = "ok",
) -> dict[str, Any]:
    return {
        "scenario": scenario,
        "query_index": query_index,
        "query": query,
        "latency_seconds": elapsed,
        "status": status,
    }


def _measure_api(
    queries: list[str],
    endpoint: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    samples: list[float] = []
    rows: list[dict[str, Any]] = []
    for query_index, query in enumerate(queries):
        started = time.perf_counter()
        try:
            with urlopen(
                f"{endpoint}?{urlencode({'keyword': query})}", timeout=30
            ) as response:
                if response.status != 200:
                    raise RuntimeError(f"API returned HTTP {response.status}")
                json.load(response)
        except (OSError, TimeoutError, RuntimeError, URLError, ValueError) as error:
            LOGGER.error(
                "API query %d/%d failed: %s", query_index + 1, len(queries), error
            )
            rows.append(
                _latency_row(
                    "api_http",
                    query_index,
                    query,
                    time.perf_counter() - started,
                    status="error",
                )
            )
            return _measurement(
                samples,
                status="error",
                error=f"Query {query_index} failed: {error}",
            ), rows
        elapsed = time.perf_counter() - started
        samples.append(elapsed)
        rows.append(_latency_row("api_http", query_index, query, elapsed))
        _log_progress("HTTP API", query_index + 1, len(queries))
    return _measurement(samples), rows


def _measure_one_api_query(endpoint: str, query: str) -> float:
    started = time.perf_counter()
    with urlopen(f"{endpoint}?{urlencode({'keyword': query})}", timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"API returned HTTP {response.status}")
        json.load(response)
    return time.perf_counter() - started


def _measure_change_detection(
    database_path: Path,
    endpoint: str,
) -> tuple[float | None, bool]:
    with sqlite3.connect(database_path) as connection:
        row = connection.execute(
            "SELECT id, source_id FROM books ORDER BY id LIMIT 1"
        ).fetchone()
        if row is None:
            return None, False
        row_id, source_id = row
        connection.execute(
            "UPDATE books SET title = title || ' benchprobe' WHERE id = ?",
            (row_id,),
        )
        connection.commit()

    started = time.perf_counter()
    with urlopen(
        f"{endpoint}?{urlencode({'keyword': 'benchprobe'})}",
        timeout=120,
    ) as response:
        if response.status != 200:
            raise RuntimeError(f"API returned HTTP {response.status}")
        results = json.load(response)
    elapsed = time.perf_counter() - started
    found = any(book.get("source_id") == source_id for book in results)
    return elapsed, found


def _backup_database(source: Path, destination: Path) -> None:
    with (
        sqlite3.connect(source) as source_connection,
        sqlite3.connect(destination) as target_connection,
    ):
        source_connection.backup(target_connection)


def _ensure_port_available(host: str, port: int) -> None:
    with socket.socket() as connection:
        try:
            connection.bind((host, port))
        except OSError as error:
            raise RuntimeError(
                f"Required port {port} is unavailable; stop the existing service and retry."
            ) from error


def _child_environment() -> dict[str, str]:
    environment = os.environ.copy()
    python_path = [str(PROJECT_ROOT / "src"), str(PROJECT_ROOT)]
    if environment.get("PYTHONPATH"):
        python_path.append(environment["PYTHONPATH"])
    environment["PYTHONPATH"] = os.pathsep.join(python_path)
    return environment


def _launch_api(
    database_path: Path, log_dir: Path
) -> tuple[subprocess.Popen[bytes], BinaryIO, float]:
    command = [
        sys.executable,
        "-m",
        "benchmark._server",
        "--database",
        str(database_path),
        "--host",
        API_HOST,
        "--port",
        str(API_PORT),
    ]
    return _launch_process(
        command,
        f"http://{API_HOST}:{API_PORT}/openapi.json",
        log_dir / "api.log",
    )


def _launch_static_server(
    log_dir: Path,
) -> tuple[subprocess.Popen[bytes], BinaryIO, float]:
    command = [
        sys.executable,
        "-m",
        "http.server",
        str(STATIC_PORT),
        "--bind",
        API_HOST,
    ]
    return _launch_process(
        command,
        f"http://{API_HOST}:{STATIC_PORT}/src/webpage/webpage.html",
        log_dir / "static.log",
    )


def _launch_process(
    command: list[str],
    ready_url: str,
    log_path: Path,
) -> tuple[subprocess.Popen[bytes], BinaryIO, float]:
    log_file = log_path.open("wb")
    started = time.perf_counter()
    try:
        process = subprocess.Popen(
            command,
            cwd=PROJECT_ROOT,
            env=_child_environment(),
            stdout=log_file,
            stderr=subprocess.STDOUT,
        )
    except OSError:
        log_file.close()
        raise
    try:
        _wait_for_url(ready_url, process)
    except OSError, RuntimeError, TimeoutError, URLError:
        _stop_process(process)
        log_file.flush()
        log_file.seek(0)
        error_log = log_file.read().decode("utf-8", errors="replace")[-2000:]
        log_file.close()
        raise RuntimeError(f"Could not start service at {ready_url}: {error_log}")
    return process, log_file, time.perf_counter() - started


def _wait_for_url(url: str, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Service exited with status {process.returncode}")
        try:
            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except OSError, TimeoutError, URLError:
            time.sleep(0.1)
    raise TimeoutError(f"Service did not become ready at {url}")


def _read_process_rss_mib(pid: int) -> float | None:
    status_file = Path(f"/proc/{pid}/status")
    if not status_file.is_file():
        return None
    for line in status_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) / 1024
    return None


def _stop_process(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


async def _measure_browser_paths(
    queries: list[str],
    *,
    include_catalog: bool,
    catalog_delay_seconds: float,
) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    try:
        async with async_playwright() as playwright:
            LOGGER.info("Launching headless Chromium")
            browser = await playwright.chromium.launch(headless=True)
            LOGGER.info("Measuring local UI DOM latency (%d queries)", len(queries))
            local = await _measure_local_dom(browser, queries)
            results["web_dom"] = local
            if include_catalog:
                LOGGER.info(
                    "Measuring live NTHU Primo DOM latency (%d queries; %.1f s minimum delay)",
                    len(queries),
                    catalog_delay_seconds,
                )
                results["catalog_dom"] = await _measure_catalog_dom(
                    browser,
                    queries,
                    catalog_delay_seconds,
                )
            else:
                results["catalog_dom"] = {
                    "measurement": _measurement([], status="skipped"),
                    "rows": [],
                }
            await browser.close()
    except (PlaywrightError, OSError, RuntimeError, TimeoutError) as error:
        LOGGER.error("Browser measurement failed: %s", error)
        results.setdefault(
            "web_dom",
            {
                "measurement": _measurement([], status="error", error=str(error)),
                "rows": [],
            },
        )
        if include_catalog:
            results.setdefault(
                "catalog_dom",
                {
                    "measurement": _measurement([], status="error", error=str(error)),
                    "rows": [],
                },
            )
    return results


async def _measure_local_dom(
    browser: Any,
    queries: list[str],
) -> dict[str, Any]:
    page = await browser.new_page()
    samples: list[float] = []
    rows: list[dict[str, Any]] = []
    try:
        for query_index, query in enumerate(queries):
            url = (
                f"http://{API_HOST}:{STATIC_PORT}/src/webpage/results.html"
                f"?keyword={quote(query, safe='')}"
            )
            started = time.perf_counter()
            response = await page.goto(
                url, wait_until="domcontentloaded", timeout=30_000
            )
            if response is not None and response.status >= 400:
                raise RuntimeError(f"Local webpage returned HTTP {response.status}")
            await page.wait_for_function(
                """() => {
                    const status = document.querySelector('.status-msg');
                    return document.querySelector('.result-count')
                        || document.querySelector('.book-card')
                        || (status && !status.textContent.includes('正在向資料庫查詢中'));
                }""",
                timeout=30_000,
            )
            error_text = (
                await page.locator(".status-msg").inner_text()
                if await page.locator(".status-msg").count()
                else ""
            )
            if "無法連線到搜尋 API" in error_text:
                raise RuntimeError(error_text)
            elapsed = time.perf_counter() - started
            samples.append(elapsed)
            rows.append(_latency_row("web_dom", query_index, query, elapsed))
            _log_progress("Local browser UI", query_index + 1, len(queries))
    except (PlaywrightError, RuntimeError, TimeoutError) as error:
        LOGGER.error(
            "Local browser query %d/%d failed: %s",
            len(samples) + 1,
            len(queries),
            error,
        )
        return {
            "measurement": _measurement(
                samples,
                status="error",
                error=f"Browser query {len(samples)} failed: {error}",
            ),
            "rows": rows,
        }
    finally:
        await page.close()
    return {"measurement": _measurement(samples), "rows": rows}


async def _measure_catalog_dom(
    browser: Any,
    queries: list[str],
    delay_seconds: float,
) -> dict[str, Any]:
    page = await browser.new_page(locale="zh-TW")
    samples: list[float] = []
    rows: list[dict[str, Any]] = []
    try:
        for query_index, query in enumerate(queries):
            url = SearchListFetcher.build_url(query)
            started = time.perf_counter()
            response = await page.goto(
                url, wait_until="domcontentloaded", timeout=45_000
            )
            if response is not None and response.status >= 400:
                raise RuntimeError(f"Catalog returned HTTP {response.status}")
            await page.wait_for_function(
                """() => {
                    const container = document.querySelector('#searchResultsContainer');
                    if (!container) return false;
                    if (container.querySelector('h3.item-title a[href*="docid="]')) {
                        return true;
                    }
                    const loading = container.querySelector(
                        '[aria-busy="true"], [role="progressbar"], [class*="spinner"]'
                    );
                    return !loading && container.textContent.trim().length > 0;
                }""",
                timeout=30_000,
            )
            elapsed = time.perf_counter() - started
            samples.append(elapsed)
            rows.append(_latency_row("catalog_dom", query_index, query, elapsed))
            _log_progress("NTHU Primo", query_index + 1, len(queries), interval=25)
            if delay_seconds and query_index + 1 < len(queries):
                await asyncio.sleep(delay_seconds)
    except (PlaywrightError, RuntimeError, TimeoutError) as error:
        LOGGER.error(
            "NTHU Primo query %d/%d failed: %s", len(samples) + 1, len(queries), error
        )
        return {
            "measurement": _measurement(
                samples,
                status="error",
                error=f"Catalog query {len(samples)} failed: {error}",
            ),
            "rows": rows,
        }
    finally:
        await page.close()
    return {"measurement": _measurement(samples), "rows": rows}


def _log_progress(
    label: str,
    completed: int,
    total: int,
    *,
    interval: int = 100,
) -> None:
    if completed == 1 or completed % interval == 0 or completed == total:
        LOGGER.info("%s progress: %d/%d", label, completed, total)


if __name__ == "__main__":
    raise SystemExit(main())
