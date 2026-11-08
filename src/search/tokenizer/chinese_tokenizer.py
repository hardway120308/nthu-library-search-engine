class ChineseTokenizer:

    def __init__(self, mp: set[str], max_length: int):
        self.mp = mp
        self.max_length = max_length

    def tokenize_chinese(self, text: str) -> list[str]:
        length = len(text)
        tokenized = []
        i = 0
        while i < length:
            for j in range(min(i + self.max_length, length), i, -1):
                if text[i:j] in self.mp:
                    tokenized.append(text[i:j])
                    i = j
                    break
            else:
                tokenized.append(text[i])
                i += 1

        return tokenized
