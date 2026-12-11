import math
from collections import Counter, defaultdict

_K1 = 1.5
_B = 0.75


class BM25:
    """Rank tokenized documents with the BM25 scoring function."""

    def __init__(self, documents: list[list[str]]) -> None:
        self.documents = documents
        self.document_term_frequencies = [Counter(document) for document in documents]
        self.document_lengths = [len(document) for document in documents]
        self.average_document_length = (
            sum(self.document_lengths) / len(self.document_lengths)
            if self.document_lengths
            else 0.0
        )

        document_frequencies: defaultdict[str, int] = defaultdict(int)
        for document in documents:
            for token in set(document):
                document_frequencies[token] += 1

        document_count = len(documents)
        self.inverse_document_frequencies = {
            token: math.log1p((document_count - frequency + 0.5) / (frequency + 0.5))
            for token, frequency in document_frequencies.items()
        }

    def search(
        self,
        query: list[str],
        limit: int | None = None,
        threshold: float | None = None,
    ) -> list[tuple[int, float]]:
        """Return document indexes ranked by BM25 score."""
        if threshold is not None and (not math.isfinite(threshold) or threshold < 0.0):
            raise ValueError("threshold must be a finite non-negative number")

        query_frequencies = Counter(query)
        scored: list[tuple[int, float]] = []
        if self.average_document_length > 0.0:
            for index, term_frequencies in enumerate(self.document_term_frequencies):
                document_length = self.document_lengths[index]
                score = 0.0
                for token, query_frequency in query_frequencies.items():
                    term_frequency = term_frequencies.get(token, 0)
                    inverse_document_frequency = self.inverse_document_frequencies.get(
                        token, 0.0
                    )
                    if term_frequency == 0 or inverse_document_frequency == 0.0:
                        continue

                    length_normalization = _K1 * (
                        1.0 - _B + _B * document_length / self.average_document_length
                    )
                    term_score = (
                        inverse_document_frequency
                        * term_frequency
                        * (_K1 + 1.0)
                        / (term_frequency + length_normalization)
                    )
                    score += query_frequency * term_score
                if score > 0.0 and (threshold is None or score >= threshold):
                    scored.append((index, score))

        scored.sort(key=lambda result: (-result[1], result[0]))
        if limit is not None:
            if limit < 0:
                raise ValueError("limit must be non-negative")
            return scored[:limit]
        return scored
