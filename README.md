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

Automatic mode requires one or more seed `--keyword` options. It uses
`data/tokenizer/cassotis_tc.txt` by default; override it with
`--tokenizer-vocabulary`. The pending-keyword queue is limited to 1,000 terms
by default; configure it with `--keyword-queue-limit`. New terms discovered
while the queue is full are skipped (they can be added if discovered again
later); discoveries resume when a later keyword search frees space. The crawl
continues until the queue is empty, so it can run for a long time; press Ctrl+C
to stop it. The queue is not persisted, so provide the seed keywords again
after restarting. Discovered book IDs are saved using the selected output file
or database synchronizer.

The crawler opens a visible browser. Complete the library login if prompted.

### Fetch book details

Fetch details for temporary records in a SQLite database:

```bash
uv run nthu-library-search-engine update-details \
  --database data/library.db
```

### Search the database

Search uses the inverted index, TF-IDF, and cosine similarity ranking:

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

### Run Web Server

First, create a web server in project root directory.
```bash
python -m http.server 5500 --bind 127.0.0.1
```

Then, open the web.
```bash
xdg-open http://127.0.0.1:5500/src/webpage/webpage.html
```

