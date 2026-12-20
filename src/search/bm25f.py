import math
from collections import Counter, defaultdict
from collections.abc import Set as AbstractSet

from .search_document import SearchField

_K1 = 1.5
_B = 0.75
_FIELDS: tuple[SearchField, ...] = (
    "title",
    "authors",
    "subjects",
    "summary",
    "publisher",
    "language",
    "isbn",
)


class BM25F:
    """Rank fielded documents with BM25F."""

    def __init__(
        self,
        documents: list[dict[SearchField, list[str]]],
    ) -> None:
        self.documents = documents
        self.document_term_frequencies: list[dict[SearchField, Counter[str]]] = [
            {field: Counter(field_tokens) for field, field_tokens in document.items()}
            for document in documents
        ]
        self.document_field_lengths: list[dict[SearchField, int]] = [
            {field: len(field_tokens) for field, field_tokens in document.items()}
            for document in documents
        ]
        self.average_field_lengths: dict[SearchField, float] = {
            field: (
                sum(lengths.get(field, 0) for lengths in self.document_field_lengths)
                / len(documents)
                if documents
                else 0.0
            )
            for field in _FIELDS
        }

        document_frequencies: defaultdict[str, int] = defaultdict(int)
        for document in documents:
            for token in {
                token for field_tokens in document.values() for token in field_tokens
            }:
                document_frequencies[token] += 1

        document_count = len(documents)
        self.inverse_document_frequencies = {
            token: math.log1p((document_count - frequency + 0.5) / (frequency + 0.5))
            for token, frequency in document_frequencies.items()
        }

    def search(
        self,
        query: list[str],
        field_weights: dict[SearchField, float],
        limit: int | None = None,
        threshold: float | None = None,
        *,
        candidate_indexes: AbstractSet[int] | None = None,
    ) -> list[tuple[int, float]]:
        """Return BM25F-ranked documents, optionally limited to candidate indexes."""
        if threshold is not None and (not math.isfinite(threshold) or threshold < 0.0):
            raise ValueError("threshold must be a finite non-negative number")
        if any(
            not math.isfinite(weight) or weight < 0.0
            for weight in field_weights.values()
        ):
            raise ValueError("field weights must be finite and non-negative")
        if limit is not None and limit < 0:
            raise ValueError("limit must be non-negative")

        query_frequencies = Counter(query)
        scored: list[tuple[int, float]] = []
        document_indexes = (
            range(len(self.document_term_frequencies))
            if candidate_indexes is None
            else candidate_indexes
        )
        for index in document_indexes:
            field_frequencies = self.document_term_frequencies[index]
            score = 0.0
            for token, query_frequency in query_frequencies.items():
                inverse_document_frequency = self.inverse_document_frequencies.get(
                    token, 0.0
                )
                if inverse_document_frequency == 0.0:
                    continue

                weighted_term_frequency = 0.0
                for field, field_weight in field_weights.items():
                    if field_weight == 0.0:
                        continue
                    field_term_frequencies = field_frequencies.get(field)
                    term_frequency = (
                        field_term_frequencies.get(token, 0)
                        if field_term_frequencies is not None
                        else 0
                    )
                    average_length = self.average_field_lengths[field]
                    if term_frequency == 0 or average_length == 0.0:
                        continue

                    field_length = self.document_field_lengths[index].get(field, 0)
                    length_normalization = 1.0 - _B + _B * field_length / average_length
                    weighted_term_frequency += (
                        field_weight * term_frequency / length_normalization
                    )

                if weighted_term_frequency > 0.0:
                    score += (
                        query_frequency
                        * inverse_document_frequency
                        * weighted_term_frequency
                        * (_K1 + 1.0)
                        / (weighted_term_frequency + _K1)
                    )

            if score > 0.0 and (threshold is None or score >= threshold):
                scored.append((index, score))

        scored.sort(key=lambda result: (-result[1], result[0]))
        return scored[:limit] if limit is not None else scored
