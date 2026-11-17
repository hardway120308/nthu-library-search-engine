from pathlib import Path

from cli.main import main
from database.connection import DatabaseConnection
from database.models import Book
from database.repository import BookRepository


def test_search_command_searches_database_and_prints_score(
    tmp_path: Path,
    capsys,
) -> None:
    database_path = tmp_path / "library.db"
    with DatabaseConnection(database_path) as database:
        database.initialize_schema()

    repository = BookRepository(DatabaseConnection(database_path))
    repository.upsert(
        Book(
            source_id="database-book",
            title="Database systems",
            cover=None,
            publish_year=2026,
            summary="database",
            language="en",
            isbn="isbn-database",
            publisher="publisher",
            authors=("author",),
            subjects=("computing",),
        )
    )
    repository.upsert(
        Book(
            source_id="python-book",
            title="Python programming",
            cover=None,
            publish_year=2025,
            summary="python",
            language="en",
            isbn="isbn-python",
            publisher="publisher",
            authors=("author",),
            subjects=("computing",),
        )
    )

    vocabulary_path = tmp_path / "vocabulary.txt"
    vocabulary_path.write_text("", encoding="utf-8")

    assert (
        main(
            [
                "search",
                "--database",
                str(database_path),
                "--tokenizer-vocabulary",
                str(vocabulary_path),
                "database",
            ]
        )
        == 0
    )

    output = capsys.readouterr().out
    assert "Database systems" in output
    assert "score=" in output
    assert "source_id=database-book" in output
