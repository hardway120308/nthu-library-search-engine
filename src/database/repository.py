"""SQLite repository template for books and crawl runs."""

import sqlite3

from database.connection import DatabaseConnection
from database.models import Author, Book, Publisher, Subject


class BookRepository:
    def __init__(self, database: DatabaseConnection):
        self.db = database

    def upsert_author(self, cur: sqlite3.Cursor, author: Author | str) -> int:
        """
        upsert a row of subjects table, returning the id of the row of the author_name
        """
        cmd = """
        INSERT INTO authors(name) VALUES(?)
        ON CONFLICT (name) DO UPDATE SET name = name
        RETURNING id
        """
        author_name = author.name if isinstance(author, Author) else author
        cur.execute(cmd, (author_name,))

        return cur.fetchone()[0]

    def upsert_publisher(self, cur: sqlite3.Cursor, publisher: Publisher | str) -> int:
        """
        upsert a row of subjects table, returning the id of the row of the publisher_name
        """
        cmd = """
        INSERT INTO publishers(name) VALUES(?)
        ON CONFLICT (name) DO UPDATE SET name = name
        RETURNING id
        """
        publisher_name = (
            publisher.name if isinstance(publisher, Publisher) else publisher
        )
        cur.execute(cmd, (publisher_name,))

        return cur.fetchone()[0]

    def upsert_subject(self, cur: sqlite3.Cursor, subject: Subject | str) -> int:
        """
        upsert a row of subjects table, returning the id of the row of the subject_name
        """
        cmd = """
        INSERT INTO subjects(name) VALUES(?)
        ON CONFLICT (name) DO UPDATE SET name = name
        RETURNING id
        """
        subject_name = subject.name if isinstance(subject, Subject) else subject
        cur.execute(cmd, (subject_name,))

        return cur.fetchone()[0]

    def upsert_book_table(
        self,
        cur: sqlite3.Cursor,
        source_id: str,
        title: str,
        cover: str | None,
        publish_year: int,
        summary: str,
        language: str,
        isbn: str,
        publisher_id: int,
    ) -> int:
        """
        upsert a row of Book table, returning the id of the row of the source_id
        """

        cmd = """
        INSERT INTO books(source_id, title, cover, publish_year, summary, language, isbn, publisher_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(source_id) DO UPDATE SET
        source_id = source_id,
        title = excluded.title,
        cover = excluded.cover,
        publish_year = excluded.publish_year,
        summary = excluded.summary,
        language = excluded.language,
        isbn = excluded.isbn,
        publisher_id = excluded.publisher_id
        RETURNING id
        """

        cur.execute(
            cmd,
            (
                source_id,
                title,
                cover,
                publish_year,
                summary,
                language,
                isbn,
                publisher_id,
            ),
        )

        return cur.fetchone()[0]

    def delete_book_authors_join_table_rows(
        self, cur: sqlite3.Cursor, book_id: int, author_ids: list[int]
    ):
        """
        delete the row that's unnecessary after update in book_authors table
        """
        placeholders = ", ".join(["?"] * len(author_ids))
        cmd = f"""
        DELETE FROM book_authors
        WHERE book_id = ? AND author_id NOT IN ({placeholders})
        """

        inputs = (book_id,) + tuple(author_ids)
        cur.execute(cmd, inputs)

    def delete_book_subjects_join_table_rows(
        self, cur: sqlite3.Cursor, book_id: int, subject_ids: list[int]
    ):
        """
        delete the row that's unnecessary after update in book_subjects table
        """
        placeholders = ", ".join(["?"] * len(subject_ids))
        cmd = f"""
        DELETE FROM book_subjects
        WHERE book_id = ? AND subject_id NOT IN ({placeholders})
        """

        inputs = (book_id,) + tuple(subject_ids)
        cur.execute(cmd, inputs)

    def delete_book(self, source_id: str) -> bool:
        """
        delete a book and all of its nested metadata.
        """
        with self.db as conn, conn.transaction() as cur:
            cmd = "DELETE FROM books WHERE source_id = ?"
            cur.execute(cmd, (source_id,))
        return cur.rowcount > 0

    def upsert_book_authors_join_table(
        self, cur: sqlite3.Cursor, book_id: int, author_id: int
    ):
        """
        upsert a row to book_authors table
        """
        cmd = """
        INSERT INTO book_authors(book_id, author_id) VALUES(?, ?)
        ON CONFLICT(book_id, author_id) DO NOTHING
        """

        cur.execute(cmd, (book_id, author_id))

    def upsert_book_subjects_join_table(
        self, cur: sqlite3.Cursor, book_id: int, subject_id: int
    ):
        """
        upsert a row to book_subjects table
        """
        cmd = """
        INSERT INTO book_subjects(book_id, subject_id) VALUES(?, ?)
        ON CONFLICT(book_id, subject_id) DO NOTHING
        """

        cur.execute(cmd, (book_id, subject_id))

    def upsert(self, new_book: Book) -> bool:
        """
        Upsert one book and all of its nested metadata.

        Return False when a database constraint prevents this book from being
        persisted. The transaction is rolled back so partial metadata is not
        retained.
        """
        try:
            with self.db as conn, conn.transaction() as cur:
                author_ids: list[int] = []
                for author in new_book.authors:
                    author_ids.append(self.upsert_author(cur, author))

                publisher_id = self.upsert_publisher(cur, new_book.publisher)

                subject_ids: list[int] = []
                for subject in new_book.subjects:
                    subject_ids.append(self.upsert_subject(cur, subject))

                book_id = self.upsert_book_table(
                    cur,
                    new_book.source_id,
                    new_book.title,
                    new_book.cover,
                    new_book.publish_year,
                    new_book.summary,
                    new_book.language,
                    new_book.isbn,
                    publisher_id,
                )

                self.delete_book_authors_join_table_rows(cur, book_id, author_ids)
                self.delete_book_subjects_join_table_rows(cur, book_id, subject_ids)

                for author_id in author_ids:
                    self.upsert_book_authors_join_table(cur, book_id, author_id)

                for subject_id in subject_ids:
                    self.upsert_book_subjects_join_table(cur, book_id, subject_id)
        except sqlite3.IntegrityError:
            return False

        return True

    def upsert_book(self, new_book: Book) -> bool:
        """Backward-compatible alias for :meth:`upsert`."""
        return self.upsert(new_book)

    def upsert_book_ids(self, source_ids: list[str]) -> None:
        """Insert source IDs as temporary books until details are fetched."""
        if not source_ids:
            return

        with self.db as conn, conn.transaction() as cur:
            cur.executemany(
                """
                INSERT INTO books(
                    source_id,
                    title,
                    publish_year,
                    summary,
                    language,
                    isbn
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_id) DO NOTHING
                """,
                [
                    (
                        source_id,
                        "暫存書籍",
                        0,
                        "尚未抓取書籍詳細資料",
                        "unknown",
                        f"temporary:{source_id}",
                    )
                    for source_id in source_ids
                ],
            )

    def find_source_ids_needing_details(self) -> list[str]:
        """Return source IDs whose records still contain temporary ISBN data."""
        with self.db as conn:
            if conn.raw_conn is None:
                raise RuntimeError("Database connection is not open")
            rows = conn.raw_conn.execute(
                """
                SELECT source_id
                FROM books
                WHERE isbn LIKE 'temporary:%'
                ORDER BY id
                """
            ).fetchall()
            return [row[0] for row in rows]

    def find_all_books(self) -> list[Book]:
        """Return all books with the metadata needed for full-text search."""
        with self.db as conn:
            if conn.raw_conn is None:
                raise RuntimeError("Database connection is not open")
            conn.raw_conn.row_factory = sqlite3.Row
            rows = conn.raw_conn.execute(
                """
                SELECT
                    books.source_id,
                    books.title,
                    books.cover,
                    books.publish_year,
                    books.summary,
                    books.language,
                    books.isbn,
                    publishers.name AS publisher,
                    GROUP_CONCAT(DISTINCT authors.name) AS authors,
                    GROUP_CONCAT(DISTINCT subjects.name) AS subjects
                FROM books
                LEFT JOIN publishers ON books.publisher_id = publishers.id
                LEFT JOIN book_authors ON books.id = book_authors.book_id
                LEFT JOIN authors ON book_authors.author_id = authors.id
                LEFT JOIN book_subjects ON books.id = book_subjects.book_id
                LEFT JOIN subjects ON book_subjects.subject_id = subjects.id
                GROUP BY books.id
                ORDER BY books.id
                """
            ).fetchall()

            books: list[Book] = []
            for row in rows:
                author_names = (row["authors"] or "").split(",")
                subject_names = (row["subjects"] or "").split(",")
                books.append(
                    Book(
                        source_id=row["source_id"],
                        title=row["title"],
                        cover=row["cover"],
                        publish_year=int(row["publish_year"]),
                        summary=row["summary"] or "",
                        language=row["language"],
                        isbn=row["isbn"],
                        publisher=row["publisher"] or "unknown",
                        authors=tuple(name for name in author_names if name)
                        or ("unknown",),
                        subjects=tuple(name for name in subject_names if name)
                        or ("unknown",),
                    )
                )
            return books

    def find_book_by_source_id(self, source_id: str) -> Book:
        """
        return a instance of Book contain the information corresponding to the given source_id
        """

        with self.db as conn:
            if conn.raw_conn is None:
                raise RuntimeError("Database connection is not open")
            conn.raw_conn.row_factory = sqlite3.Row
            cur = conn.raw_conn.cursor()

            query = """
            SELECT
            books.source_id,
            books.title,
            books.cover,
            books.publish_year,
            books.summary,
            books.language,
            books.isbn,
            publishers.name AS publisher,
            GROUP_CONCAT(DISTINCT authors.name) AS authors,
            GROUP_CONCAT(DISTINCT subjects.name) AS subjects
            FROM books
            INNER JOIN publishers ON books.publisher_id = publishers.id
            INNER JOIN book_authors ON books.id = book_authors.book_id
            INNER JOIN authors ON book_authors.author_id = authors.id
            INNER JOIN book_subjects ON books.id = book_subjects.book_id
            INNER JOIN subjects ON book_subjects.subject_id = subjects.id
            WHERE books.source_id = ?
            GROUP BY source_id
            """
            cur.execute(query, (source_id,))

            res = cur.fetchone()
            if res is None:
                raise LookupError("cannot find corresponding book by the source_id")

            res = dict(res)
            res["authors"] = tuple(Author(name) for name in res["authors"].split(","))
            res["subjects"] = tuple(
                Subject(name) for name in res["subjects"].split(",")
            )
            res["publisher"] = Publisher(res["publisher"])

            res["publish_year"] = int(res["publish_year"])

            return Book(**res)
