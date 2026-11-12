# NTHU Library Search Engine

## Requirements

- Python `>= 3.14`
- [`uv`](https://docs.astral.sh/uv/)
- Playwright Chromium

Install dependencies:

```bash
uv sync
uv run playwright install chromium
```

The crawler always opens a visible browser. Complete the NTHU login in the
browser and press Enter in the terminal when prompted.

## Usage

Run a crawl:

```bash
uv run nthu-library-search-engine crawl
```

Search specific keywords by repeating `--keyword`:

```bash
uv run nthu-library-search-engine crawl \
  --keyword "圖書館" \
  --keyword "資訊工程"
```

The crawler visits every available result page for each keyword and writes
unique book IDs to `data/book_ids.txt`.
Timeout operations are retried up to five total attempts.

Common options:

```bash
uv run nthu-library-search-engine crawl \
  --output data/my_book_ids.txt \
  --log-level INFO
```

Write temporary book records to SQLite instead:

```bash
uv run nthu-library-search-engine crawl \
  --database data/library.db
```

Use either `--output` or `--database`, not both.

Fetch details for all temporary records in an existing SQLite database:

```bash
uv run nthu-library-search-engine update-details \
  --database data/library.db
```

Use `--help` for all options:

```bash
uv run nthu-library-search-engine crawl --help
```
