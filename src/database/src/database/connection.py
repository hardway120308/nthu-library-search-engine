"""Database connection interface."""

from pathlib import Path
from typing import NoReturn


class DatabaseConnection:
    def __init__(self, database_path: str | Path):
        raise NotImplementedError

    def connect(self) -> NoReturn:
        raise NotImplementedError

    def transaction(self) -> NoReturn:
        raise NotImplementedError

    def initialize_schema(self) -> NoReturn:
        raise NotImplementedError
