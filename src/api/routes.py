"""FastAPI route template."""


from fastapi import FastAPI, HTTPException

# TODO: from fastapi import APIRouter, Depends, Query
# TODO: from search.service import BookSearchService
from api.schemas import DetailedBookResponse
from database.connection import DatabaseConnection
from database.repository import Book, BookRepository

app = FastAPI()

def create_router():
    # TODO: 建立 APIRouter。
    # TODO: 註冊 health、book detail、statistics 與 search routes。
    raise NotImplementedError


def get_search_service():
    # TODO: 建立或取得 BookSearchService dependency。
    raise NotImplementedError


@app.get("/api/search")
def search_books(keyword: str):
    # TODO: 讀取 query、author、isbn、subject、page 與 limit。
    # TODO: 呼叫 BookSearchService 並回傳 BookSearchResponse。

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

@app.get("/api/book", response_model= DetailedBookResponse)
def get_book(source_id):
    # TODO: 依 source_id 取得單筆書目。
    # TODO: 找不到資料時回傳適當的 HTTP error。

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
