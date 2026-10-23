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
async with WebClient(
    storage_state_path=".auth/nthu-storage-state.json"
) as client:
    ...
```

The saved session can expire. If the site redirects to login again, rerun the
login command. This flow does not bypass CAPTCHA or other access controls.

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
