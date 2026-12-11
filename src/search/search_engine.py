"""Integrated inverted-index and BM25 search."""

import math

from .bm25 import BM25
from .inverted_index.inverted_index import (
    EmptyKeywordsError,
    InvertedIndex,
)
from .tokenizer import Tokenizer
from .tokenizer.map_loader import MapLoader


class SearchEngine:
    """Search string documents with an inverted-index candidate filter."""

    def __init__(
        self,
        documents: list[str],
        tokenizer: Tokenizer | None = None,
        index: InvertedIndex | None = None,
    ) -> None:
        self.documents = list(documents)
        # TODO: Consider set path by environment variable or config file via dotenv
        self.tokenizer = tokenizer or self._default_tokenizer(
            "data/tokenizer/cassotis_tc.txt"
        )
        self.tokenized_documents = [
            self.tokenizer.tokenize(document) for document in self.documents
        ]
        indexed_documents = [
            (str(document_index), tokens)
            for document_index, tokens in enumerate(self.tokenized_documents)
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
