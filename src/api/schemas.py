"""Pydantic request and response schema template."""


# TODO: from typing import List, Optional
from pydantic import BaseModel, Field


class DetailedBookResponse(BaseModel):
    # TODO: 繼承 pydantic BaseModel。
    # TODO: 定義書目與館藏 response 欄位。

    source_id: str
    title: str
    cover: str
    publish_year: int
    summary: str
    language: str
    isbn: str
    publisher: str
    authors: list[str]
    subjects: list[str]

class ShortBookResponse(BaseModel):
    # TODO: 繼承 pydantic BaseModel。
    # TODO: 定義 items、page、limit 與 total 欄位。

    source_id: str
    title: str
    authors: list[str]

class StatisticsResponse:
    # TODO: 繼承 pydantic BaseModel。
    # TODO: 定義書目總數、啟用數與最近同步資訊。

    def __init__(self, *args, **kwargs):
        raise NotImplementedError
