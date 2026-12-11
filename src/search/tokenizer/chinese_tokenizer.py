class ChineseTokenizer:
    def __init__(self, mp: set[str], max_length: int):
        self.mp = mp
        self.max_length = max_length

    def fmm(self, text: str) -> list[str]:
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

    def bmm(self, text: str) -> list[str]:
        length = len(text)
        tokenized = []
        i = length
        while i > 0:
            for j in range(max(i - self.max_length, 0), i):
                if text[j:i] in self.mp:
                    tokenized.append(text[j:i])
                    i = j
                    break
            else:
                tokenized.append(text[i - 1])
                i -= 1

        return tokenized[::-1]

    def tokenize_chinese(self, text: str) -> list[str]:
        fmm_tokenized = self.fmm(text)
        bmm_tokenized = self.bmm(text)

        if fmm_tokenized == bmm_tokenized:
            return fmm_tokenized

        fmm_length = len(fmm_tokenized)
        bmm_length = len(bmm_tokenized)
        if fmm_length != bmm_length:
            return fmm_tokenized if fmm_length < bmm_length else bmm_tokenized

        fmm_single_words = sum(1 for token in fmm_tokenized if len(token) == 1)
        bmm_single_words = sum(1 for token in bmm_tokenized if len(token) == 1)
        if fmm_single_words != bmm_single_words:
            return (
                fmm_tokenized if fmm_single_words < bmm_single_words else bmm_tokenized
            )

        return bmm_tokenized
