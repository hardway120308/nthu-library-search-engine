"""Pydantic request and response schema template."""


# TODO: from typing import List, Optional
# TODO: from pydantic import BaseModel, Field


class BookResponse:
    # TODO: 繼承 pydantic BaseModel。
    # TODO: 定義書目與館藏 response 欄位。

    def __init__(self, *args, **kwargs):
        raise NotImplementedError


class BookSearchResponse:
    # TODO: 繼承 pydantic BaseModel。
    # TODO: 定義 items、page、limit 與 total 欄位。

    def __init__(self, *args, **kwargs):
        raise NotImplementedError


class StatisticsResponse:
    # TODO: 繼承 pydantic BaseModel。
    # TODO: 定義書目總數、啟用數與最近同步資訊。

    def __init__(self, *args, **kwargs):
        raise NotImplementedError
