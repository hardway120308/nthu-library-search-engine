import opencc
from datasets import Dataset, load_dataset


class DataLoader:
    def __init__(self):
        self.converter = opencc.OpenCC("s2tw")

    def to_traditional(self, data: dict[str]) -> dict[str]:
        assert len(data["tokens"]) == len(data["ner_tags"])
        data["tokens"] = [self.converter.convert(token) for token in data["tokens"]]
        #data["tokens"] = list(self.converter.convert(''.join(data["tokens"])))

        return data

    def load(self) -> Dataset:
        ds = load_dataset("unimelb-nlp/wikiann", "zh", split="train")
        traditional_ds = ds.map(self.to_traditional)

        return traditional_ds

