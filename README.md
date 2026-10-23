# nthu-library-search-engine
Final Project of "Introduction to Programming I"

## Library login

Do not copy session cookies into source code. Create a private Playwright
storage-state file by completing the normal login flow in a visible browser:

```bash
uv run python -m scraper.auth
```

The command opens the NTHU library page. Complete the login yourself, wait
until the library page is displayed, and press Enter in the terminal. The
state is saved to `.auth/nthu-storage-state.json`, which is ignored by Git.
The file contains credentials and must not be shared.

Load that state in the scraper:

```python
client = WebClient()
await client.login()
try:
    fetcher = SearchListFetcher(client)
    await fetcher.visit()
    results = await fetcher.get_results()
finally:
    await client.close()
```

`login()` uses `.auth/nthu-storage-state.json` by default. A custom state file
can be supplied when needed:

```python
client = WebClient()
await client.login("/path/to/nthu-storage-state.json")
try:
    ...
finally:
    await client.close()
```

The saved session can expire. If the site redirects to login again, rerun the
login command. This flow does not bypass CAPTCHA or other access controls.

`WebClient` uses a visible browser by default. When used as an async context
manager, it opens the library page before the fetcher starts, so you can see
the login page and the subsequent crawl:

```python
async with WebClient() as client:
    fetcher = SearchListFetcher(client)
    await fetcher.visit()
```

Complete login before starting the fetcher if the saved session has expired.
Fetcher retries only wait and retry; they do not reload the page or open a
second login browser.

For the library's infinite-scroll results, the fetcher scrolls in small
overlapping viewport-sized steps without animation so the browser can process
each request deterministically. After every step it waits one second, checks
both `scrollHeight` and the number of result links, and checks visible loading
indicators (`aria-busy`, progress bars, loading elements, and spinners). It
stops only after four consecutive one-second checks at the bottom with no
growth and no visible loading indicator. It fails explicitly if the page never
stabilizes, which prevents a slow response from being mistaken for the end of
the result set.

## Fetcher timeout retry

All public operations on `SearchListFetcher` and `BookDetailFetcher` retry
Playwright timeouts through the shared `Fetcher._run_with_retry` policy.
Non-timeout exceptions are not retried and the final timeout is re-raised.
The defaults are two retries (three total attempts), a 0.5 second initial
delay, and exponential backoff with a factor of 2.

Configure the policy when creating a fetcher:

```python
fetcher = SearchListFetcher(
    client,
    max_retries=3,
    retry_delay=1.0,
    backoff_factor=2.0,
)
```

`max_retries=0` disables retries. Each retry reloads the current page before
the next attempt, which is useful when a timed-out Playwright action left the
page in a stale state. The retry boundary surrounds one complete operation
(`visit`, `next_page`, `get_results`, or `get_details`), so nested calls do
not multiply the configured retry count.

Before the final retry, the fetcher pauses and asks the user to inspect or
complete login in the already-open browser. Press Enter in the terminal to
continue the final retry. This pause is not shown when no retry remains.

## Persisting fetched book IDs

Fetcher results can be passed to a `CrawlSynchronizer` implementation. The
text implementation appends one unique book ID per line and skips IDs that are
already present:

```python
from scraper.sync import TextFileSynchronizer

synchronizer = TextFileSynchronizer("data/book_ids.txt")
results = await fetcher.get_results()
synchronizer.sync(results)
```

`SQLiteSynchronizer` currently defines the persistence boundary but raises
`NotImplementedError` until the database schema and repository are ready.

## CLI crawl command

The CLI entrypoint creates a `WebClient`, runs `SearchListFetcher`, and sends
each page of book IDs to `TextFileSynchronizer`:

```bash
uv run nthu-library-search-engine crawl
```

By default this crawls all available result pages and writes to
`data/book_ids.txt`. The crawler stops when a page has no book IDs or when the
next-page button is missing or disabled. Common options are:

```bash
uv run nthu-library-search-engine crawl \
  --output data/book_ids.txt \
  --storage-state .auth/nthu-storage-state.json
```

The CLI displays crawl progress and retry warnings in the terminal. Use
`--log-level` to control verbosity:

```bash
uv run nthu-library-search-engine crawl --log-level DEBUG
uv run nthu-library-search-engine crawl --log-level WARNING
```

Available levels are `DEBUG`, `INFO` (default), `WARNING`, and `ERROR`.

Use `--headless` only after a valid Playwright storage-state file has been
created:

```bash
uv run nthu-library-search-engine crawl --headless
```

For the initial login, run `uv run python -m scraper.auth`, then use the
saved storage-state file with the crawl command. The command returns a
non-zero exit code and logs an error if crawling fails. Run
`uv run nthu-library-search-engine --help` or
`uv run nthu-library-search-engine crawl --help` for all options.
