import logging

import pytest

import scraper
import scraper.fetcher

Logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_scraper():
    async with scraper.client.WebClient() as client:
        url = "https://www.nthu.edu.tw/"
        page = await client.goto(url)
        await page.wait_for_load_state("load")
        # print page's title
        print(f"Page title: {await page.title()}")
        # print all the links on the page
        # Locate all anchor elements and get them as a list
        link_elements = await page.locator("a").all()

        print(f"Found {len(link_elements)} links on {url}:\n")

        for index, link in enumerate(link_elements, start=1):
            href = await link.get_attribute("href")
            raw_text = await link.inner_text()
            text = raw_text.strip().replace("\n", " ")  # Clean up multiline text

            print(f"{index}. Text: '{text}'")
            print(f"   URL:  {href}\n")


@pytest.mark.asyncio
async def test_fetch_search_page():
    async with scraper.client.WebClient() as client:
        """Test Search Result Fetcher"""
        fetcher = scraper.fetcher.SearchListFetcher(client)
        book_ids: set[str] = set()
        await fetcher.visit()

        for i in range(100):
            Logger.info(f"Phase {i + 1} started")
            results = await fetcher.get_results()
            assert len(results) > 0, "Results should not be empty"
            previous_books_count = len(book_ids)
            book_ids.update(results)
            delta_books_count = len(book_ids) - previous_books_count
            Logger.info(f"Phase {i + 1} added {delta_books_count} new unique book IDs")
            await fetcher.next_page()

        Logger.info(f"Total unique book IDs fetched: {len(book_ids)}")


@pytest.mark.asyncio
async def test_fetch_book_detail():
    BOOK_ID = "alma990030603990206774"
    async with scraper.client.WebClient() as client:
        """Test Book Detail Fetcher"""
        fetcher = scraper.fetcher.BookDetailFetcher(client, book_id=BOOK_ID)

        await fetcher.visit()
        book_details = await fetcher.get_details()
        assert book_details, "Book details should not be empty"
        Logger.info(f"Book details: {book_details}")


@pytest.mark.asyncio
async def test_search_list_and_find_book_detail():
    "Test both for SearchListFetcher and BookDetailFetcher"
    list_fetcher = scraper.fetcher.SearchListFetcher(scraper.client.WebClient())
    await list_fetcher.visit()
    for i in range(5):
        Logger.info(f"Phase {i + 1} started")
        await list_fetcher.next_page()
        try:
            results = await list_fetcher.get_results()
        except StopIteration:
            Logger.info("No more pages to navigate.")
            break
        assert len(results) == 20, "Results should contain 20 items"
        Logger.info(f"Phase {i + 1} results: {len(results)} items")

        # For each result, fetch the book detail
        for book_id in results:
            detail_fetcher = scraper.fetcher.BookDetailFetcher(
                list_fetcher.client, book_id=book_id
            )
            await detail_fetcher.visit()
            book_details = await detail_fetcher.get_details()
            Logger.info(f"Book details for {book_id}: {book_details}")
