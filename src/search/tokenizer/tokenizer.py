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
                res = self.chinese_tokenizer.tokenize_chinese(chop)
                resovoir = []
                for token in res:
                    if len(token) == 1:
                        resovoir.append(token)

                    else:
                        name_extracted = self.name_extractor.extract(''.join(resovoir))
                        tokenized.extend(name_extracted)
                        tokenized.append(token)
                        resovoir = []

                name_extracted = self.name_extractor.extract(''.join(resovoir))
                tokenized.extend(name_extracted)

            else:
                tokenized.append(chop)

        return tokenized
