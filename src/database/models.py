"""Data models used by the database repository."""

from dataclasses import dataclass


@dataclass(frozen=True, eq=False)
class Author:
    """A book author."""

    name: str

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Author):
            return self.name == other.name
        return isinstance(other, str) and self.name == other

    def __hash__(self) -> int:
        return hash(self.name)


@dataclass(frozen=True, eq=False)
class Subject:
    """A book subject."""

    name: str

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Subject):
            return self.name == other.name
        return isinstance(other, str) and self.name == other

    def __hash__(self) -> int:
        return hash(self.name)


@dataclass(frozen=True)
class Publisher:
    """A book publisher."""

    name: str


@dataclass(frozen=True)
class Book:
    """A book and its related nested metadata."""

    source_id: str
    title: str
    cover: str | None
    publish_year: int
    summary: str
    language: str
    isbn: str
    publisher: Publisher | str
    authors: tuple[Author | str, ...]
    subjects: tuple[Subject | str, ...]

    def __post_init__(self) -> None:
        if isinstance(self.publisher, str):
            object.__setattr__(self, "publisher", Publisher(self.publisher))
        object.__setattr__(
            self,
            "authors",
            tuple(
                author if isinstance(author, Author) else Author(author)
                for author in self.authors
            ),
        )
        object.__setattr__(
            self,
            "subjects",
            tuple(
                subject if isinstance(subject, Subject) else Subject(subject)
                for subject in self.subjects
            ),
        )
