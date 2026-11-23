import re


class PreProcess:
    @staticmethod
    def tokenize_by_language(content: str) -> list[str]:
        pattern = r"[\u4e00-\u9fa5]+|[a-zA-Z]+|\d+"
        split_by_languages = [
            t.casefold() if re.fullmatch(r"[a-zA-Z]+", t) else t
            for t in re.findall(pattern, content)
            if t.strip()
        ]
        return split_by_languages

    @staticmethod
    def is_chinese(text: str) -> bool:
        return bool(ord(text[0]) > 122)
