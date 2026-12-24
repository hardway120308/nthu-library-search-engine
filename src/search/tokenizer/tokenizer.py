import opencc

from .chinese_tokenizer import ChineseTokenizer
from .preprocess import PreProcess
from .viterbi import NameExtractor


class Tokenizer:
    def __init__(self, mp: set[str], max_length: int) -> None:
        self.chinese_tokenizer = ChineseTokenizer(mp, max_length)
        self.name_extractor = NameExtractor()
        self.converter = opencc.OpenCC("s2twp")

    def tokenize(self, content: str) -> list[str]:
        tokenized: list[str] = []
        chops = PreProcess.tokenize_by_language(content)
        for chop in chops:
            if PreProcess.is_chinese(chop):
                chop = self.converter.convert(chop)
                name, remain = self.name_extractor.extract(chop)
                tokenized.extend(name)
                for piece in remain:
                    tokenized.extend(self.chinese_tokenizer.tokenize_chinese(piece))

            else:
                tokenized.append(chop)

        return tokenized
