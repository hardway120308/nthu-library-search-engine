"""FastAPI route template."""


import dataclasses

from fastapi import FastAPI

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
    d = {"source_id": "source_id1",
         "title": "title1",
         "cover": "cover1",
         "publish_year": "1",
         "summary": "summary1",
         "language": "language1",
         "isbn": "isbn1",
         "publisher": "publisher1",
         "authors": ("author1", "author2"),
         "subjects": ("subject1", "subject2")}
    book = Book(**d)
    books = [book] * 10

    books = [dataclasses.asdict(book) for book in books]
    return books

@app.get("/api/book", response_model= DetailedBookResponse)
def get_book(source_id):
    # TODO: 依 source_id 取得單筆書目。
    # TODO: 找不到資料時回傳適當的 HTTP error。

    conn = DatabaseConnection("data/library.db")
    bp = BookRepository(conn)
    book = bp.find_book_by_source_id(source_id= source_id)

    return book

def get_statistics():
    # TODO: 回傳資料庫書目與最近同步統計。
    raise NotImplementedError
