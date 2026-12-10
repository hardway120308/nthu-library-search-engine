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
        self.subject_search_engine: SearchEngine
        self.refresh()

    def refresh(self) -> None:
        """Reload books from the database and rebuild the in-memory index."""
        self.books = self.repository.find_all_books()
        documents = [self._document(book) for book in self.books]
        self.search_engine = SearchEngine(documents, tokenizer=self.tokenizer)
        subject_documents = [
            self._document(book, title_weight=2, author_weight=1, subject_weight=6)
            for book in self.books
        ]
        self.subject_search_engine = SearchEngine(
            subject_documents,
            tokenizer=self.search_engine.tokenizer,
        )
        

    @staticmethod
    def _document(book: Book,
        title_weight: int = 3,
        author_weight: int = 2,
        subject_weight: int = 2,) -> str:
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
        weighted_title = " ".join([book.title] * title_weight) if book.title else ""
        weighted_authors = " ".join([authors] * author_weight) if authors else ""
        weighted_subjects = " ".join([subjects] * subject_weight) if subjects else ""
        return f"{weighted_title} {weighted_authors} {weighted_subjects} {book.summary} {publisher} {book.language} {book.isbn}"

    def search(
        self,
        query: str,
        limit: int | None = None,
        threshold: float | None = None,
        mode: str = "keyword",
    ) -> list[SearchResult]:
        engine = (
            self.subject_search_engine
            if mode == "subject"
            else self.search_engine
        )
        return [
            SearchResult(book=self.books[document_index], score=score)
            for document_index, score in engine.search(
                query,
                limit=limit,
                threshold=threshold,
            )
        ]
    def search_by_subject(
        self,
        subject: str,
        limit: int | None = None,
    ) -> list[SearchResult]:
        """Return books matching the given subject name."""
        target = subject.strip().lower()
        if not target:
            return []

        results = [
            SearchResult(book=book, score=1.0)
            for book in self.books
            if any(
                target in (s.name if isinstance(s, Subject) else s).lower()
                for s in book.subjects
            )
        ]
        return results[:limit] if limit is not None else results
