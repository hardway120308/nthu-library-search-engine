from dataclasses import dataclass
from typing import Literal

SearchField = Literal[
    "title",
    "authors",
    "subjects",
    "summary",
    "publisher",
    "language",
    "isbn",
]


@dataclass(frozen=True)
class SearchDocument:
    """Searchable book text kept in separate fields."""

    title: str = ""
    authors: str = ""
    subjects: str = ""
    summary: str = ""
    publisher: str = ""
    language: str = ""
    isbn: str = ""

    @property
    def fields(self) -> tuple[tuple[SearchField, str], ...]:
        return (
            ("title", self.title),
            ("authors", self.authors),
            ("subjects", self.subjects),
            ("summary", self.summary),
            ("publisher", self.publisher),
            ("language", self.language),
            ("isbn", self.isbn),
        )
