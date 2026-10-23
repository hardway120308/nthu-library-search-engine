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
overlapping viewport-sized steps with smooth browser scrolling. Each step
waits through Playwright for the browser to process lazy-loading, then checks
both `scrollHeight` and the number of result links. It stops only after four
consecutive checks at the bottom without either metric growing, and fails
explicitly if the page never stabilizes.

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
