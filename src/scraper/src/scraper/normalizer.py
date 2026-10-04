"""Normalize Primo records into the database-facing book model."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections.abc import Iterable
from typing import Any


class BookNormalizer:
    def normalize(self, raw_book: dict[str, Any]) -> dict[str, Any]:
        source_id = self.normalize_text(raw_book.get("source_id"))
        title = self.normalize_text(raw_book.get("title"))
        detail_url = self.normalize_text(raw_book.get("detail_url"))
        if not source_id or not title or not detail_url:
            raise ValueError("source_id, title and detail_url are required")

        normalized: dict[str, Any] = {
            "source_id": source_id,
            "title": title,
            "cover_url": self.normalize_text(
                raw_book.get("cover_url") or raw_book.get("image")
            ),
            "authors": self.normalize_list(raw_book.get("authors")),
            "publish_year": self.normalize_publish_year(raw_book.get("publish_year")),
            "keywords": self.normalize_list(raw_book.get("keywords")),
            "description": self.normalize_text(
                raw_book.get("description") or raw_book.get("abstract")
            ),
            "language": self.normalize_text(raw_book.get("language")),
            "isbn": self.normalize_isbn(raw_book.get("isbn")),
            "publishers": self.normalize_list(
                raw_book.get("publishers") or raw_book.get("publisher")
            ),
            "subjects": self.normalize_list(raw_book.get("subjects")),
            "edition": self.normalize_edition(raw_book.get("edition")),
            "detail_url": detail_url,
            "availability": raw_book.get("availability") or [],
        }
        normalized["raw_hash"] = self.calculate_raw_hash(normalized)
        return normalized

    @staticmethod
    def normalize_text(value: Any) -> str | None:
        if value is None:
            return None
        text = unicodedata.normalize("NFKC", str(value))
        text = re.sub(r"\s+", " ", text).strip()
        return text or None

    def normalize_list(self, value: Any) -> list[str]:
        if value is None:
            return []
        values: Iterable[Any] = value if isinstance(value, (list, tuple, set)) else [value]
        result: list[str] = []
        for item in values:
            text = self.normalize_text(item)
            if not text:
                continue
            for part in re.split(r"\s*[|；;]\s*", text):
                if part and part not in result:
                    result.append(part)
        return result

    def normalize_isbn(self, value: Any) -> str | None:
        candidates = self.normalize_list(value)
        valid: list[str] = []
        for candidate in candidates:
            compact = re.sub(r"[^0-9Xx]", "", candidate).upper()
            if len(compact) in (10, 13) and compact not in valid:
                valid.append(compact)
        return ", ".join(valid) or None

    def normalize_publish_year(self, value: Any) -> int | None:
        match = re.search(r"\b((?:1[5-9]\d{2}|20\d{2}|21\d{2}))\b", str(value or ""))
        return int(match.group(1)) if match else None

    def normalize_edition(self, value: Any) -> int | None:
        text = self.normalize_text(value) or ""
        match = re.search(r"(?:第\s*)?(\d+)\s*(?:版|st|nd|rd|th)", text, re.I)
        if match:
            return int(match.group(1))
        return 1 if "初版" in text else None

    def calculate_raw_hash(self, normalized_book: dict[str, Any]) -> str:
        payload = json.dumps(normalized_book, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
