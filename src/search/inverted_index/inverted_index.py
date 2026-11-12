from collections import defaultdict


class EmptyKeywordsError(ValueError):
    """Raised when an inverted-index query has no keywords."""


class InvertedIndex:
    def __init__(self, documents: list[tuple[str, list[str]]]) -> None:
        self.table: defaultdict[str, list[str]] = defaultdict(list)
        self.build_documents(documents)

    def add_document(self, document: tuple[str, list[str]]) -> None:
        """
        update the table from new tokens.
        """
        source_id, tokens = document
        for token in tokens:
            self.table[token].append(source_id)

    def build_documents(self, documents: list[tuple[str, list[str]]]) -> None:
        for document in documents:
            self.add_document(document)

    def search(self, keywords: list[str]) -> set[str]:
        if not keywords:
            raise EmptyKeywordsError("keywords must not be empty")

        source_ids = set(self.table.get(keywords[0], []))
        for key in keywords[1:]:
            source_ids.update(self.table.get(key, []))

        return source_ids
