# nthu-library-search-engine
Final Project of "Introduction to Programming I"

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
