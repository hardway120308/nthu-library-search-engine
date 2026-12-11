"""FastAPI route template."""

from fastapi import APIRouter, HTTPException, Query

from api.schemas import DetailedBookResponse, ShortBookResponse
from database.connection import DatabaseConnection
from database.repository import BookRepository
from search.service import BookSearchService
from search.tokenizer import Tokenizer
from search.tokenizer.map_loader import MapLoader


def create_router():
    # TODO: 建立 APIRouter。
    # TODO: 註冊 health、book detail、statistics 與 search routes。
    api_router = APIRouter()
    api_router.add_api_route(
        path="/api/search",
        endpoint=search_books,
        methods=["GET"],
        response_model=list[ShortBookResponse],
    )

    api_router.add_api_route(
        path="/api/book",
        endpoint=get_book,
        methods=["GET"],
        response_model=DetailedBookResponse,
    )

    return api_router


def get_search_service():
    # TODO: 建立或取得 BookSearchService dependency。
    raise NotImplementedError


def search_books(
    keyword: str | None = None,
    subject: str | None = None,
    threshold: float | None = Query(
        default=None,
        ge=0.0,
        allow_inf_nan=False,
        description="Minimum non-negative raw BM25F score; no fixed upper bound.",
    ),
):
    query = subject if subject else keyword
    if not query:
        return []
    mode = "subject" if subject else "keyword"
    vocabulary = MapLoader("data/tokenizer/cassotis_tc.txt")
    tokenizer = Tokenizer(vocabulary.mp, vocabulary.max_length)
    conn = DatabaseConnection("data/library.db")
    repo = BookRepository(conn)
    service = BookSearchService(repo, tokenizer)
    results = service.search(query, threshold=threshold, mode=mode)
    books = [res.book for res in results]

    return books


def get_book(source_id):

    conn = DatabaseConnection("data/library.db")
    bp = BookRepository(conn)
    try:
        book = bp.find_book_by_source_id(source_id=source_id)

    except LookupError:
        raise HTTPException(status_code=404, detail="book not found")

    return book


def get_statistics():
    # TODO: 回傳資料庫書目與最近同步統計。
    raise NotImplementedError
