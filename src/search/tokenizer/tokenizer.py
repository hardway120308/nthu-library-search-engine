from .chinese_tokenizer import ChineseTokenizer
from .preprocess import PreProcess


class Tokenizer:
    def __init__(self, mp: set[str], max_length: int) -> None:
        self.chinese_tokenizer = ChineseTokenizer(mp, max_length)

    def tokenize(self, content: str) -> list[str]:
        tokenized: list[str] = []
        chops = PreProcess.tokenize_by_language(content)
        for chop in chops:
            if PreProcess.is_chinese(chop):
                tokenized.extend(self.chinese_tokenizer.tokenize_chinese(chop))

            else:
                tokenized.append(chop)

        return tokenized
