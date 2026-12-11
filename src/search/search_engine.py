"""Integrated inverted-index and BM25F search."""

import math

from .bm25f import BM25F
from .inverted_index.inverted_index import (
    EmptyKeywordsError,
    InvertedIndex,
)
from .search_document import SearchDocument, SearchField
from .tokenizer import Tokenizer
from .tokenizer.map_loader import MapLoader

_DEFAULT_FIELD_WEIGHTS: dict[SearchField, float] = {
    "title": 1.0,
    "authors": 1.0,
    "subjects": 1.0,
    "summary": 1.0,
    "publisher": 1.0,
    "language": 1.0,
    "isbn": 1.0,
}


class SearchEngine:
    """Search fielded documents with an inverted-index candidate filter."""

    def __init__(
        self,
        documents: list[SearchDocument],
        tokenizer: Tokenizer | None = None,
        index: InvertedIndex | None = None,
    ) -> None:
        self.documents = list(documents)
        # TODO: Consider set path by environment variable or config file via dotenv
        self.tokenizer = tokenizer or self._default_tokenizer(
            "data/tokenizer/cassotis_tc.txt"
        )
        self.tokenized_field_documents = [
            {field: self.tokenizer.tokenize(value) for field, value in document.fields}
            for document in self.documents
        ]
        indexed_documents = [
            (
                str(document_index),
                list(
                    dict.fromkeys(
                        token for tokens in field_tokens.values() for token in tokens
                    )
                ),
            )
            for document_index, field_tokens in enumerate(
                self.tokenized_field_documents
            )
        ]
        # TODO: Load index from cache if available, otherwise build and cache it
        self.index = index or InvertedIndex(indexed_documents)
        self.bm25f = BM25F(self.tokenized_field_documents)

    def _default_tokenizer(self, path: str) -> Tokenizer:
        vocabulary = MapLoader(path)
        tokenizer = Tokenizer(vocabulary.mp, vocabulary.max_length)
        return tokenizer

    def search(
        self,
        keyword: str,
        limit: int | None = None,
        threshold: float | None = None,
        field_weights: dict[SearchField, float] | None = None,
    ) -> list[tuple[int, float]]:
        """Return matching document indexes and BM25F scores."""
        results = []
        try:
            if threshold is not None and (
                not math.isfinite(threshold) or threshold < 0.0
            ):
                raise ValueError("threshold must be a finite non-negative number")

            query_tokens = self.tokenizer.tokenize(keyword)
            if not query_tokens:
                raise EmptyKeywordsError("keywords must not be empty")

            candidate_ids = self.index.search(query_tokens)
            if not candidate_ids:
                return []

            candidate_indexes = {int(document_id) for document_id in candidate_ids}
            ranked = self.bm25f.search(
                query_tokens,
                field_weights if field_weights is not None else _DEFAULT_FIELD_WEIGHTS,
                threshold=threshold,
            )
            results = [
                (document_index, score)
                for document_index, score in ranked
                if document_index in candidate_indexes
            ]

            if limit is not None:
                if limit < 0:
                    raise ValueError("limit must be non-negative")
                return results[:limit]
        except EmptyKeywordsError:
            pass
        return results
