"""Parse raw library detail fields into database models."""

import re
from collections.abc import Mapping

from database.models import Author, Book, Publisher, Subject


def _normalise_label(label: str) -> str:
    return re.sub(r"[^\w]", "", label).casefold()


def _value(
    values: dict[str, str],
    *labels: str,
    default: str | None = "",
) -> str | None:
    for label in labels:
        result = values.get(_normalise_label(label))
        if result:
            return result
    return default


def _split_values(value: str, separators: str) -> tuple[str, ...]:
    if not value:
        return ("unknown",)
    values = re.split(separators, value)
    return tuple(item.strip() for item in values if item.strip()) or ("unknown",)


def _isbn_value(source_id: str, values: dict[str, str]) -> str:
    for label, result in values.items():
        if not result or not (
            "isbn" in label or "國際標準書號" in label or "識別號" in label
        ):
            continue

        match = re.search(
            r"(?<!\d)(?:97[89][ -]?)?(?:\d[ -]?){9}[\dXx](?!\d)",
            result,
        )
        if match:
            return re.sub(r"[ -]", "", match.group()).upper()
    return f"unknown:{source_id}"


def parse_book_details(source_id: str, details: Mapping[str, str]) -> Book:
    """Convert raw detail-fetcher labels and values into a Book."""
    values = {
        _normalise_label(key): value.strip() for key, value in details.items() if value
    }

    author_text = _value(
        values,
        "Author",
        "Authors",
        "作者",
        default=None,
    )
    if not author_text:
        for label, result in values.items():
            if (
                "author" in label
                or "creator" in label
                or "著者" in label
                or "作者" in label
                or "主要作者" in label
                or "責任者" in label
            ):
                author_text = result
                break

    publish_year_text = _value(
        values,
        "Publication Date",
        "出版日期",
        "出版年",
        "Date",
        "日期",
        default="0",
    )
    year_match = re.search(r"\d{4}", publish_year_text or "")

    return Book(
        source_id=source_id,
        title=_value(values, "Title", "題名", "書名", default=source_id) or source_id,
        cover=_value(values, "Cover", "封面", default=None),
        publish_year=int(year_match.group()) if year_match else 0,
        summary=_value(values, "Description", "摘要", "內容簡介") or "",
        language=_value(values, "Language", "語言", default="unknown") or "unknown",
        isbn=_isbn_value(source_id, values),
        publisher=Publisher(
            _value(values, "Publisher", "出版者", "出版社", default="unknown")
            or "unknown"
        ),
        authors=tuple(
            Author(name)
            for name in _split_values(
                author_text or "",
                r"[;；、/\n]+",
            )
            if name != "unknown"
        )
        or (Author("unknown"),),
        subjects=tuple(
            Subject(name)
            for name in _split_values(
                _value(values, "Subject", "Subjects", "主題", "主題詞") or "",
                r"\s*--\s*|[,;；、\n]+",
            )
            if name != "unknown"
        )
        or (Subject("unknown"),),
    )
