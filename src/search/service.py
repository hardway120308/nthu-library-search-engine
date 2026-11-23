"""Database-backed book search service."""

from dataclasses import dataclass

from database.models import Author, Book, Publisher, Subject
from database.repository import BookRepository
from search.search_engine import SearchEngine
from search.tokenizer import Tokenizer


@dataclass(frozen=True)
class SearchResult:
    """A book returned by search together with its relevance score."""

    book: Book
    score: float


class BookSearchService:
    """Build searchable documents from books and rank matching books."""

    def __init__(
        self,
        repository: BookRepository,
        tokenizer: Tokenizer | None = None,
    ) -> None:
        self.repository = repository
        self.tokenizer = tokenizer
        self.books: list[Book] = []
        self.search_engine: SearchEngine
        self.refresh()

    def refresh(self) -> None:
        """Reload books from the database and rebuild the in-memory index."""
        self.books = self.repository.find_all_books()
        documents = [self._document(book) for book in self.books]
        self.search_engine = SearchEngine(documents, tokenizer=self.tokenizer)

    @staticmethod
    def _document(book: Book) -> str:
        """Combine all configured searchable fields into one document."""
        authors = " ".join(
            author.name if isinstance(author, Author) else author
            for author in book.authors
        )
        subjects = " ".join(
            subject.name if isinstance(subject, Subject) else subject
            for subject in book.subjects
        )
        publisher = (
            book.publisher.name
            if isinstance(book.publisher, Publisher)
            else book.publisher
        )
        return f"{book.title} {book.language} {book.summary} {authors} {publisher} {subjects} {book.isbn}"

    def search(
        self,
        query: str,
        limit: int | None = None,
        threshold: float | None = None,
    ) -> list[SearchResult]:
        """
        Return books ranked by cosine similarity.

        @param query: The search query.
        @param limit: The maximum number of results to return.
        @param threshold: The optional minimum cosine similarity score.
        @return: A list of search results.
        """
        return [
            SearchResult(book=self.books[document_index], score=score)
            for document_index, score in self.search_engine.search(
                query,
                limit=limit,
                threshold=threshold,
            )
        ]
