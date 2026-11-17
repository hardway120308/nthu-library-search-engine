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

## Chinese Tokenizer Vocabulary

Use the Traditional Chinese vocabulary from
[Cassotis Lexicon](https://github.com/shenmin/cassotis-lexicon):

```bash
uv run nthu-library-search-engine download-tokenizer-vocabulary
```

This command downloads the TSV dictionary, removes duplicates, sorts the
entries, and generates `data/tokenizer/cassotis_tc.txt`. Use `--download-path`
and `--output` to override the source and output paths.

Cassotis Lexicon is licensed under **CC BY-SA 4.0**. Preserve the attribution
and share-alike requirements when distributing the generated vocabulary.
Load it at runtime as follows:

```python
from search.tokenizer.map_loader import MapLoader
from search.tokenizer.tokenizer import Tokenizer

vocabulary = MapLoader("data/tokenizer/cassotis_tc.txt")
tokenizer = Tokenizer(vocabulary.mp, vocabulary.max_length)
tokens = tokenizer.tokenize("清華大學圖書館")
```

The vocabulary only changes the input data; it does not change the existing
longest-match tokenization algorithm.


## Set Environment Variable

First, create a `.env` file in the project root directory

In Development
```
HOST=127.0.0.1
PORT=8000
RELOAD=True
```

In production
```
HOST=0.0.0.0
PORT=8000
RELOAD=False
```

