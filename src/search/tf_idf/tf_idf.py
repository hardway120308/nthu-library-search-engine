import math
from collections import Counter, defaultdict


class TFIDF:
    def __init__(self, documents: list[list[str]]) -> None:
        self.idf: dict[str, float] = {}
        self.tfidf: list[dict[str, float]] = []
        self.documents = documents

    def fit(self) -> None:
        """Calculate inverse document frequency for all document tokens."""
        self.idf = {}
        document_frequency: defaultdict[str, int] = defaultdict(int)
        for document in self.documents:
            for token in set(document):
                document_frequency[token] += 1

        document_count = len(self.documents)
        for token, frequency in document_frequency.items():
            self.idf[token] = math.log((document_count + 1) / (frequency + 1))

    def transform(self) -> None:
        """Build normalized TF-IDF vectors for each document."""
        self.tfidf = []
        for document in self.documents:
            counts = Counter(document)
            document_length = len(document)
            vector = (
                {
                    token: self.idf[token] * count / document_length
                    for token, count in counts.items()
                }
                if document_length
                else {}
            )
            self.tfidf.append(vector)

    def fit_transform(self) -> list[dict[str, float]]:
        """Fit IDF values and transform documents into TF-IDF vectors."""
        self.fit()
        self.transform()
        return self.tfidf

    def transform_query(self, query: list[str]) -> dict[str, float]:
        """Return the TF-IDF vector for a query using the fitted IDF values."""
        counts = Counter(query)
        query_length = len(query)
        if not query_length:
            return {}

        return {
            token: (count / query_length) * self.idf[token]
            for token, count in counts.items()
            if token in self.idf
        }

    @staticmethod
    def cosine_similarity(left: dict[str, float], right: dict[str, float]) -> float:
        """Return the cosine similarity between two sparse vectors."""
        common_tokens = left.keys() & right.keys()
        numerator = sum(left[token] * right[token] for token in common_tokens)
        left_norm = math.sqrt(sum(value**2 for value in left.values()))
        right_norm = math.sqrt(sum(value**2 for value in right.values()))

        if left_norm == 0 or right_norm == 0:
            return 0.0
        return numerator / (left_norm * right_norm)

    def search(
        self,
        query: list[str],
        limit: int | None = None,
        threshold: float | None = None,
    ) -> list[tuple[int, float]]:
        """Rank documents by cosine similarity to a tokenized query."""
        if threshold is not None and not 0.0 <= threshold <= 1.0:
            raise ValueError("threshold must be between 0.0 and 1.0")

        if len(self.tfidf) != len(self.documents):
            self.fit_transform()

        query_vector = self.transform_query(query)
        scored = [
            (index, self.cosine_similarity(query_vector, document_vector))
            for index, document_vector in enumerate(self.tfidf)
        ]
        minimum_score = threshold if threshold is not None else 0.0
        scored = [
            (index, score)
            for index, score in scored
            if score >= minimum_score and score > 0
        ]
        scored.sort(key=lambda result: (-result[1], result[0]))

        if limit is not None:
            if limit < 0:
                raise ValueError("limit must be non-negative")
            return scored[:limit]
        return scored
