"""Pydantic request and response schema template."""

# TODO: from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class PublisherResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str


class AuthorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str


class DetailedBookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source_id: str
    title: str
    cover: str | None = None
    publish_year: int
    summary: str | None = None
    language: str
    isbn: str
    publisher: PublisherResponse
    authors: list[AuthorResponse]
    subjects: list[SubjectResponse]


class ShortBookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source_id: str
    title: str
    authors: list[AuthorResponse]
    cover: str | None = None


class StatisticsResponse:
    # TODO: 繼承 pydantic BaseModel。
    # TODO: 定義書目總數、啟用數與最近同步資訊。

    def __init__(self, *args, **kwargs):
        raise NotImplementedError
