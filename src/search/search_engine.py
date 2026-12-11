"""Integrated inverted-index and BM25 search."""

import math

from .bm25 import BM25
from .inverted_index.inverted_index import (
    EmptyKeywordsError,
    InvertedIndex,
)
from .search_document import SearchDocument, SearchField
from .tokenizer import Tokenizer
from .tokenizer.map_loader import MapLoader


class SearchEngine:
    """Search fielded documents with an inverted-index candidate filter."""

    def __init__(
        self,
        documents: list[SearchDocument],
        tokenizer: Tokenizer | None = None,
        index: InvertedIndex | None = None,
        field_weights: dict[SearchField, int] | None = None,
    ) -> None:
        self.documents = list(documents)
        # TODO: Consider set path by environment variable or config file via dotenv
        self.tokenizer = tokenizer or self._default_tokenizer(
            "data/tokenizer/cassotis_tc.txt"
        )
        self.field_weights = field_weights or {}
        self.tokenized_field_documents = [
            {field: self.tokenizer.tokenize(value) for field, value in document.fields}
            for document in self.documents
        ]
        self.tokenized_documents = [
            [
                token
                for field, tokens in field_tokens.items()
                for _ in range(self.field_weights.get(field, 1))
                for token in tokens
            ]
            for field_tokens in self.tokenized_field_documents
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
        self.bm25 = BM25(self.tokenized_documents)

    def _default_tokenizer(self, path: str) -> Tokenizer:
        vocabulary = MapLoader(path)
        tokenizer = Tokenizer(vocabulary.mp, vocabulary.max_length)
        return tokenizer

    def search(
        self,
        keyword: str,
        limit: int | None = None,
        threshold: float | None = None,
    ) -> list[tuple[int, float]]:
        """Return matching document indexes and BM25 scores."""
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
            ranked = self.bm25.search(query_tokens, threshold=threshold)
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
