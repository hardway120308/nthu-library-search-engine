"""FastAPI route template."""


from fastapi import APIRouter, HTTPException

# TODO: from fastapi import APIRouter, Depends, Query
# TODO: from search.service import BookSearchService
from api.schemas import DetailedBookResponse, ShortBookResponse
from database.connection import DatabaseConnection
from database.repository import BookRepository


def create_router():
    # TODO: 建立 APIRouter。
    # TODO: 註冊 health、book detail、statistics 與 search routes。
    api_router = APIRouter()
    api_router.add_api_route(
            path= "/api/search",
            endpoint= search_books,
            methods= ["GET"],
            response_model= list[ShortBookResponse]
            )

    api_router.add_api_route(
            path= "/api/book",
            endpoint= get_book,
            methods= ["GET"],
            response_model= DetailedBookResponse
            )

    return api_router

def get_search_service():
    # TODO: 建立或取得 BookSearchService dependency。
    raise NotImplementedError


def search_books(keyword: str):

    """
    tokens = Tokenizer.tokenize(keyword, {}, 1)
    source_ids = inverted_index.InvertedIndex.search(tokens)
    books = []
    for source_id in source_ids:
        books.append(BookRepository.find_by_source_id(source_id))
    """

    source_ids = ["alma990002041110206774", "alma990002660250206774", "alma990002087310206774"]
    conn = DatabaseConnection("data/library.db")
    bp = BookRepository(conn)
    books = [bp.find_book_by_source_id(source_id) for source_id in source_ids]
    return books

def get_book(source_id):

    conn = DatabaseConnection("data/library.db")
    bp = BookRepository(conn)
    try:
        book = bp.find_book_by_source_id(source_id= source_id)

    except LookupError:
        raise HTTPException(status_code= 404, detail= "book not found")

    return book

def get_statistics():
    # TODO: 回傳資料庫書目與最近同步統計。
    raise NotImplementedError
