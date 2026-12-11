"""Database-backed book search service."""

from dataclasses import dataclass

from database.models import Author, Book, Publisher, Subject
from database.repository import BookRepository
from search.search_document import SearchDocument, SearchField
from search.search_engine import SearchEngine
from search.tokenizer import Tokenizer

KEYWORD_FIELD_WEIGHTS: dict[SearchField, int] = {
    "title": 3,
    "authors": 2,
    "subjects": 2,
    "summary": 1,
    "publisher": 1,
    "language": 1,
    "isbn": 1,
}
SUBJECT_FIELD_WEIGHTS: dict[SearchField, int] = {
    "title": 2,
    "authors": 1,
    "subjects": 6,
    "summary": 1,
    "publisher": 1,
    "language": 1,
    "isbn": 1,
}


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
        self.search_engine = SearchEngine(
            documents,
            tokenizer=self.tokenizer,
            field_weights=KEYWORD_FIELD_WEIGHTS,
        )
        self.subject_search_engine = SearchEngine(
            documents,
            tokenizer=self.search_engine.tokenizer,
            field_weights=SUBJECT_FIELD_WEIGHTS,
        )

    @staticmethod
    def _document(book: Book) -> SearchDocument:
        """Create a field-preserving search document from a book."""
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
        return SearchDocument(
            title=book.title,
            authors=authors,
            subjects=subjects,
            summary=book.summary,
            publisher=publisher,
            language=book.language,
            isbn=book.isbn,
        )

    def search(
        self,
        query: str,
        limit: int | None = None,
        threshold: float | None = None,
        mode: str = "keyword",
    ) -> list[SearchResult]:
        engine = self.subject_search_engine if mode == "subject" else self.search_engine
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
