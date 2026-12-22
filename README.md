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

