"""Data models used by the database repository."""

import re
from collections.abc import Mapping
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

    @classmethod
    def from_details(cls, source_id: str, details: Mapping[str, str]) -> Book:
        """Create a book from the labels returned by the detail fetcher."""
        values = {
            _normalise_label(key): value.strip() for key, value in details.items()
        }

        def value(*labels: str, default: str | None = "") -> str | None:
            for label in labels:
                result = values.get(_normalise_label(label))
                if result:
                    return result
            return default

        def author_value() -> str:
            for label, result in values.items():
                if result and (
                    label in {"author", "authors", "creator", "creators"}
                    or "author" in label
                    or "creator" in label
                    or "著者" in label
                    or "作者" in label
                    or "主要作者" in label
                    or "責任者" in label
                ):
                    return result
            return ""

        def isbn_value() -> str:
            for label in ("isbn", "國際標準書號", "internationalstandardbooknumber"):
                result = values.get(label)
                if result:
                    if label == "isbn":
                        return result.strip()

                    match = re.search(
                        r"(?<!\d)(?:97[89][ -]?)?(?:\d[ -]?){9}[\dXx](?!\d)",
                        result,
                    )
                    if match:
                        return re.sub(r"[ -]", "", match.group()).upper()

            for label, result in values.items():
                if not result:
                    continue
                if "isbn" in label or "國際標準書號" in label or "識別號" in label:
                    match = re.search(
                        r"(?<!\d)(?:97[89][ -]?)?(?:\d[ -]?){9}[\dXx](?!\d)",
                        result,
                    )
                    if match:
                        return re.sub(r"[ -]", "", match.group()).upper()
            return ""

        publish_year_text = value(
            "Publication Date",
            "出版日期",
            "出版年",
            "Date",
            "日期",
            default="0",
        )
        year_match = re.search(r"\d{4}", publish_year_text or "")
        publish_year = int(year_match.group()) if year_match else 0

        return cls(
            source_id=source_id,
            title=value("Title", "題名", "書名", default=source_id) or source_id,
            cover=value("Cover", "封面", default=None),
            publish_year=publish_year,
            summary=value("Description", "摘要", "內容簡介") or "",
            language=value("Language", "語言", default="unknown") or "unknown",
            isbn=isbn_value() or f"unknown:{source_id}",
            publisher=value("Publisher", "出版者", "出版社", default="unknown")
            or "unknown",
            authors=_split_values(
                value("Author", "Authors", "作者", default=None) or author_value(),
                separators=r"[,;；、/\n]+",
            ),
            subjects=_split_values(
                value("Subject", "Subjects", "主題", "主題詞") or "",
                separators=r"\s*--\s*|[,;；、\n]+",
            ),
        )


def _normalise_label(label: str) -> str:
    return re.sub(r"[^\w]", "", label).casefold()


def _split_values(
    value: str,
    *,
    separators: str = r"[,;；、\n]+",
) -> tuple[str, ...]:
    if not value:
        return ("unknown",)
    values = re.split(separators, value)
    return tuple(item.strip() for item in values if item.strip()) or ("unknown",)
