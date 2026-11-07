"""Public API for the NTHU library scraper."""

from .client import WebClient as WebClient
from .entrypoint import CrawlResult as CrawlResult
from .entrypoint import crawl_book_ids as crawl_book_ids
