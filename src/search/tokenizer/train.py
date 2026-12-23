import json
from collections import Counter

from .data_loader import DataLoader


class TrainHMM:
    def __init__(self):
        self.ds = DataLoader().load()
        self.ds_length = self.ds.num_rows

    def get_bio_data(self, statuses):
        return [0 if status >= 3 else status for status in statuses]

    def calculate(self):
        n = 3
        first_status = [0] * n
        transition_cnt = [[0] * n for _ in range(n)]
        not_last_status_cnt = Counter()
        status_cnt = Counter()
        status_character_cnt = Counter()
        for data in self.ds:
            bio = self.get_bio_data(data["ner_tags"])
            token_length = len(data["tokens"])
            for i in range(1, token_length):
                if bio[i - 1] == 0 and bio[i] == 2:
                    bio[i - 1] = 1

                transition_cnt[bio[i - 1]][bio[i]] += 1

            first_status[bio[0]] += 1
            not_last_status_cnt.update(bio[:-1])
            status_cnt.update(bio)
            status_character_cnt.update(
                (status, token) for status, token in zip(bio, data["tokens"])
            )

        initial_p = [cnt / self.ds_length for cnt in first_status]

        transition_p = [
            [transition_cnt[i][j] / not_last_status_cnt[i] for j in range(n)]
            for i in range(n)
        ]

        alpha = 1
        character_cnt = [
            len(
                [
                    char
                    for (status, char), _ in status_character_cnt.items()
                    if status == i
                ]
            )
            for i in range(n)
        ]
        emission_p = {
            (status, token): (
                (value + alpha)
                / (status_cnt[status] + (character_cnt[status] + 1) * alpha)
            )
            for (status, token), value in status_character_cnt.items()
        }
        for i in range(n):
            emission_p[(i, "unknown")] = alpha / (
                status_cnt[i] + (character_cnt[i] + 1) * alpha
            )

        return initial_p, transition_p, emission_p

    def store(self, initial_p, transition_p, emission_p):
        encoded_emission_p = {
            json.dumps(key, ensure_ascii=False): value
            for key, value in emission_p.items()
        }
        params = {
            "initial_p": initial_p,
            "transition_p": transition_p,
            "emission_p": encoded_emission_p,
        }
        with open("data/tokenizer/parameters.txt", "w") as f:
            json.dump(params, f, ensure_ascii=False, indent=2)

    def get_param(self):
        initial_p, transition_p, emission_p = self.calculate()

        self.store(initial_p, transition_p, emission_p)


if __name__ == "__main__":
    train = TrainHMM()
    train.get_param()
