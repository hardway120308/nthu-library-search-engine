# import math
# from collections import Counter, defaultdict


# class TFIDF:
#     def __init__(self, documents: list[list[str]]) -> None:
#         self.idf: dict[str, float] = {}
#         self.tfidf: list[dict[str, float]] = []
#         self.documents = documents

#     def fit(self) -> None:
#         """
#         calculate idf for all tokens in documents
#         """
#         self.idf = {}
#         d: defaultdict[str, int] = defaultdict(int)
#         for document in self.documents:
#             for token in set(document):
#                 d[token] += 1

#         n = len(self.documents)
#         for token in d:
#             self.idf[token] = math.log((n + 1) / (d[token] + 1))

#     def transform(self) -> None:
#         """
#         calculate tf for all tokens in documents
#         """
#         self.tfidf = []
#         for document in self.documents:
#             c = Counter(document)
#             cur_tfidf = {}
#             n = len(document)
#             for token, cnt in c.items():
#                 tf = cnt / n if n else 0
#                 cur_tfidf[token] = self.idf[token] * tf

#             self.tfidf.append(cur_tfidf)

#     def fit_transform(self) -> list[dict[str, float]]:
#         """
#         Fill the idf and tfidf attributes by fitting the model to the documents and transforming them into TF-IDF vectors.
#         """
#         self.fit()
#         self.transform()

#         return self.tfidf

#     def transform_query(self, query: list[str]) -> dict[str, float]:
#         """Return the TF-IDF vector for a query using the fitted IDF values."""
#         counts = Counter(query)
#         length = len(query)
#         if not length:
#             return {}

#         return {
#             token: (count / length) * self.idf[token]
#             for token, count in counts.items()
#             if token in self.idf
#         }

#     @staticmethod
#     def cosine_similarity(left: dict[str, float], right: dict[str, float]) -> float:
#         """Return the cosine similarity between two sparse vectors(represented as dictionaries)."""
#         common_tokens = left.keys() & right.keys()
#         numerator = sum(left[token] * right[token] for token in common_tokens)
#         left_norm = math.sqrt(sum(value**2 for value in left.values()))
#         right_norm = math.sqrt(sum(value**2 for value in right.values()))

#         if left_norm == 0 or right_norm == 0:
#             return 0.0
#         return numerator / (left_norm * right_norm)

#     def search(
#         self,
#         query: list[str],
#         limit: int | None = None,
#         threshold: float | None = None,
#     ) -> list[tuple[int, float]]:
#         """Rank documents by their cosine similarity to a tokenized query.

#         @param query: A list of tokens representing the search query.
#         @param limit: If provided, return at most this many results. Must be non-negative.
#         @param threshold: If provided, only return scores greater than or equal to this
#             value. Must be between 0.0 and 1.0.

#         Results contain ``(document_index, score)`` pairs ordered by descending
#         score. Documents with a zero score are omitted.
#         """
#         if threshold is not None and not 0.0 <= threshold <= 1.0:
#             raise ValueError("threshold must be between 0.0 and 1.0")

#         if len(self.tfidf) != len(self.documents):
#             self.fit_transform()

#         query_vector = self.transform_query(query)
#         scored = [
#             (index, self.cosine_similarity(query_vector, document_vector))
#             for index, document_vector in enumerate(self.tfidf)
#         ]
#         minimum_score = threshold if threshold is not None else 0.0
#         scored = [
#             (index, score)
#             for index, score in scored
#             if score >= minimum_score and score > 0
#         ]
#         scored.sort(key=lambda result: (-result[1], result[0]))

#         if limit is not None:
#             if limit < 0:
#                 raise ValueError("limit must be non-negative")
#             return scored[:limit]
#         return scored
import math
from collections import Counter, defaultdict


class TFIDF:
    def __init__(self, documents: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.idf: dict[str, float] = {}
        self.tfidf: list[dict[str, float]] = []
        self.documents = documents
        self.k1 = k1
        self.b = b

    def fit(self) -> None:
        """
        calculate idf for all tokens in documents
        """
        self.idf = {}
        d: defaultdict[str, int] = defaultdict(int)
        for document in self.documents:
            for token in set(document):
                d[token] += 1

        n = len(self.documents)
        for token in d:
            self.idf[token] = math.log((n - d[token] + 0.5) / (d[token] + 0.5) + 1)

    def transform(self) -> None:
        """
        calculate tf for all tokens in documents
        """
        self.tfidf = []
        avgdl = sum(len(doc) for doc in self.documents) / len(self.documents) if self.documents else 0.0
        for document in self.documents:
            c = Counter(document)
            cur_tfidf = {}
            n = len(document)
            for token, cnt in c.items():
                tf = (cnt * (self.k1 + 1)) / (cnt + self.k1 * (1 - self.b + self.b * (n / avgdl)))
                cur_tfidf[token] = self.idf[token] * tf

            self.tfidf.append(cur_tfidf)

    def fit_transform(self) -> list[dict[str, float]]:
        """
        Fill the idf and tfidf attributes by fitting the model to the documents and transforming them into TF-IDF vectors.
        """
        self.fit()
        self.transform()

        return self.tfidf

    def transform_query(self, query: list[str]) -> dict[str, float]:
        """Return the TF-IDF vector for a query using the fitted IDF values."""
        counts = Counter(query)
        length = len(query)
        if not length:
            return {}

        return {
            token: (count / length) * self.idf[token]
            for token, count in counts.items()
            if token in self.idf
        }

    @staticmethod
    def cosine_similarity(left: dict[str, float], right: dict[str, float]) -> float:
        """Return the cosine similarity between two sparse vectors(represented as dictionaries)."""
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
        """Rank documents by their cosine similarity to a tokenized query.

        @param query: A list of tokens representing the search query.
        @param limit: If provided, return at most this many results. Must be non-negative.
        @param threshold: If provided, only return scores greater than or equal to this
            value. Must be between 0.0 and 1.0.

        Results contain ``(document_index, score)`` pairs ordered by descending
        score. Documents with a zero score are omitted.
        """
        if threshold is not None and threshold < 0.0:
            raise ValueError("threshold must be non-negative")

        if len(self.tfidf) != len(self.documents):
            self.fit_transform()

        scored = [
            (index, sum(document_vector.get(token, 0.0) for token in query))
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
