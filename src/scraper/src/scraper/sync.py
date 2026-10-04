"""Database synchronization interface.

The active scraper flow is implemented by :mod:`scraper.debug`, which keeps
raw parser output and writes it to the terminal or a JSONL file.
"""

from typing import NoReturn


class CrawlSynchronizer:
    """Reserved for a future normalization and database persistence flow."""

    def __init__(self, *args: object, **kwargs: object) -> NoReturn:
        raise NotImplementedError
