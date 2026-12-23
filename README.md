# NTHU Library Search Engine

## Requirements

- Python 3.14+
- [uv](https://docs.astral.sh/uv/)
- Playwright Chromium

Install dependencies:

```bash
uv sync
uv run playwright install chromium
```

## CLI usage

### Crawl book IDs

```bash
uv run nthu-library-search-engine crawl
```

Add search keywords with repeated `--keyword` options:

```bash
uv run nthu-library-search-engine crawl \
  --keyword "library" \
  --keyword "computer science" \
  --keyword "math"
```

By default, IDs are written to `data/book_ids.txt`. Use either an output file
or a SQLite database:

```bash
uv run nthu-library-search-engine crawl --output data/book_ids.txt
uv run nthu-library-search-engine crawl --database data/library.db
```

Enable recursive keyword discovery to tokenize book titles from search results
and search each newly discovered term:

```bash
uv run nthu-library-search-engine crawl \
  --auto-keywords \
  --keyword "機器學習"
```

Automatic mode requires one or more seed `--keyword` options.

The default vocabulary is `data/tokenizer/cassotis_tc.txt`. Use `--tokenizer-vocabulary` to change it.

The queue holds up to 1,000 terms by default. Use `--keyword-queue-limit` to change the limit.

The crawler opens a visible browser. Complete the library login if prompted.

### Fetch book details

Fetch details for temporary records in a SQLite database:

```bash
uv run nthu-library-search-engine update-details \
  --database data/library.db
```

### Search the database

Search uses an inverted index and field-aware BM25F ranking. Keyword and subject
search use separate title/author/subject field-weight profiles. BM25F scores
have no fixed upper bound; an optional `--threshold` is a finite, non-negative
minimum raw score:

- Keyword weights: title 2.5, authors 1.5, subjects 1.0, summary 0.5, and
  publisher/language/ISBN 0.25 each.
- Subject weights: title 1.0, authors 0.5, subjects 2.5, and summary,
  publisher, language, and ISBN 0.25 each.
- Scoring uses `k1=1.5`, shared `b=0.75`, and per-field average document
  lengths. These initial weights are provisional and have not been calibrated
  against relevance judgments.

```bash
uv run nthu-library-search-engine search \
  --database data/library.db \
  --limit 10 \
  --threshold 0.5 \
  "library"
```

The search command uses `data/tokenizer/cassotis_tc.txt` by default. Override
the vocabulary file with `--tokenizer-vocabulary`.

### Benchmark search performance

Run the reproducible benchmark from the project root:

```bash
uv run benchmark
```

By default, it derives 1,000 selective search terms from the current SQLite
index using seed `42`, then measures the same workload through the in-process
search service, HTTP API, local browser UI, and the live NTHU Primo catalog.
The live catalog run sends one sequential browser query per workload item with
a one-second pause between queries; use it only when you are permitted to
benchmark the catalog. Skip external requests for local-only measurements with
`--no-include-catalog`.

When both browser runs succeed, the report also calculates mean, median, and
maximum DOM-latency speedups as live-catalog latency divided by local latency.

The command also reports the database book count and file size, unique indexed
terms and postings, tokenizer and index-build time, cold API startup, API and
static-server RSS, warm API latency, and an isolated SQLite data-version
rebuild check. A SQLite snapshot keeps all measurements consistent if the
source database changes during the run; the rebuild check uses a second
temporary copy and does not modify `data/library.db`. The CLI measurement is
one cold, one-query process invocation and is reported separately from the
warmed 1,000-query comparisons.
Retrieval accuracy is not scored; no relevance labels are available.
Progress is logged for each benchmark phase, then every 100 local queries and
every 25 live catalog queries.

Playwright Chromium is required for browser timings. Keep ports 8000 and 5500
free; these are the same ports used by `start.sh`. To change the database,
query count, seed, output directory, or catalog pacing:

```bash
uv run benchmark --database data/library.db --queries 1000 --seed 42 \
  --output benchmark/results --catalog-delay-seconds 1
```

Reports are written to `benchmark/results/` as `report.md`, `results.json`,
`latencies.csv`, and `workload.txt`. The exact workload and its SHA-256 are
included for reproducibility. Failed or unavailable live-catalog measurements
are marked as errors rather than filled with mock values.

### Prepare tokenizer vocabulary

```bash
uv run nthu-library-search-engine download-tokenizer-vocabulary
```

Use `--source-url`, `--download-path`, and `--output` to override the defaults.

### Train parameters for Viterbi algorithm

```bash
python src/search/tokenizer/train.py
```

This command will calculate parameters for name recognition in tokenizer

## Help

Show all commands and options:

```bash
uv run nthu-library-search-engine --help
uv run nthu-library-search-engine search --help
```

## Open the Website

### Set Environment Variable

First, create a `.env` file in the project root directory

In Development
```
HOST=127.0.0.1
PORT=8000
RELOAD=True
```

In production (for localhost)
```
HOST=127.0.0.1
PORT=8000
RELOAD=False
```

### Run Application Server

Run the following command in project root directory.
```bash
python src/api/main.py
```

The API keeps the search index in memory and checks SQLite for committed data
changes on each search request. It rebuilds the index only after searchable
data changes.

### Run Web Server

First, create a web server in project root directory.
```bash
python -m http.server 5500 --bind 127.0.0.1
```

Then, open the web.
```bash
xdg-open http://127.0.0.1:5500/src/webpage/webpage.html
```

