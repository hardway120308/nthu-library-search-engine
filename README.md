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

Create the NTHU login state before the first crawl:

```bash
uv run python -m scraper.auth
```

Complete the login in the opened browser and press Enter in the terminal.
The state is saved to `.auth/nthu-storage-state.json`.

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

Common options:

```bash
uv run nthu-library-search-engine crawl \
  --output data/my_book_ids.txt \
  --storage-state .auth/nthu-storage-state.json \
  --log-level INFO
```

Use `--help` for all options:

```bash
uv run nthu-library-search-engine crawl --help
```
