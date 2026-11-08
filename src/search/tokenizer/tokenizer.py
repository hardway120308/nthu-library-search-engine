
class Tokenizer:

    def __init__(self, mp: set[str], max_length: int):
        self.chinese_tokenizer = ChineseTokenizer(mp, max_length)

    def tokenize(self, content: str, mp: set[str], max_length: int) -> list[str]:
        tokenized = []
        chops = PreProcess.tokenize_by_language(content)
        for chop in chops:
            if PreProcess.is_chinese(chop):
                l = self.chinese_tokenizer.tokenize_chinese(chop, mp, max_length)
                tokenized.extend(l)

            else:
                print(f"{chop} is english")
                tokenized.append(chop)

        return tokenized
