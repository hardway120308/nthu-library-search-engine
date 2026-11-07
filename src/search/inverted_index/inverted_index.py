
from collections import defaultdict

class InvertedIndex:

    def __init__(self, documents):
        self.table = defaultdict(list)
        self.build_documents(documents)

    def add_document(self, tokens: tuple[str, list[str]]):
        """
        update the table from new tokens.
        :param str source_id
        :param list[str] document store tokens
        """

        for token in tokens:
            self.table[token].append(tokens[0])

    def build_document(self, documents: list[tuple[str, list[str]]]):
        for document in documents:
            self.add_document(document)

    def search(self, keywords: list[str]):
        if not keywords:
            raise Exception("keywords is empty")
            return

        source_ids = set(self.table.get(keywords[0], []))
        for key in keywords[1:]:
            source_ids.update(set(self.table.get(key, [])))

        return source_ids
