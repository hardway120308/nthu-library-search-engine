"""FastAPI route template."""


# TODO: from fastapi import APIRouter, Depends, Query
# TODO: from search.service import BookSearchService
# TODO: from api.schemas import BookSearchResponse, BookResponse, StatisticsResponse


def create_router():
    # TODO: 建立 APIRouter。
    # TODO: 註冊 health、book detail、statistics 與 search routes。
    raise NotImplementedError


def get_search_service():
    # TODO: 建立或取得 BookSearchService dependency。
    raise NotImplementedError


def search_books():
    # TODO: 讀取 query、author、isbn、subject、page 與 limit。
    # TODO: 呼叫 BookSearchService 並回傳 BookSearchResponse。
    raise NotImplementedError


def get_book():
    # TODO: 依 source_id 取得單筆書目。
    # TODO: 找不到資料時回傳適當的 HTTP error。
    raise NotImplementedError


def get_statistics():
    # TODO: 回傳資料庫書目與最近同步統計。
    raise NotImplementedError
