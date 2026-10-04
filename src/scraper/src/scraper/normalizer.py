"""Book normalization interface."""

from typing import Any, NoReturn


class BookNormalizer:
    """Reserved for a future database-facing normalization pipeline."""

    def __init__(self) -> NoReturn:
        raise NotImplementedError

    def normalize(self, raw_book: dict[str, Any]) -> NoReturn:
        raise NotImplementedError
