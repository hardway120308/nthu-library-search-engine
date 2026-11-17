import math
from collections import Counter, defaultdict


class TFIDF:
    def __init__(self, documents: list[list[str]]) -> None:
        self.idf: dict[str, float] = {}
        self.tfidf: list[dict[str, float]] = []
        self.documents = documents

    def fit(self) -> None:
        """
        calculate idf for all tokens in documents
        """
        d: defaultdict[str, int] = defaultdict(int)
        for document in self.documents:
            for token in set(document):
                d[token] += 1

        n = len(self.documents)
        for token in d:
            self.idf[token] = math.log((n + 1) / (d[token] + 1))

    def transform(self) -> None:
        """
        calculate tf for all tokens in documents
        """
        for document in self.documents:
            c = Counter(document)
            cur_tfidf = {}
            n = len(document)
            for token, cnt in c.items():
                tf = cnt / n
                cur_tfidf[token] = self.idf[token] * tf

            self.tfidf.append(cur_tfidf)

    def fit_transform(self) -> list[dict[str, float]]:
        self.fit()
        self.transform()

        return self.tfidf


def main() -> None:
    documents = [["t1", "t2"], ["t2", "t3"]]
    score = TFIDF(documents)
    print(score.fit_transform())
    print(score.idf)


if __name__ == "__main__":
    main()
