import json
import math


class NameExtractor:
    def __init__(self):
        self.initial_p, self.transition_p, self.emission_p = self.get_params()

    def get_params(self):
        with open("data/tokenizer/parameters.txt", "r") as f:
            params = json.load(f)

        decoded_emission_p = {
            tuple(json.loads(key)): math.log(value)
            for key, value in params["emission_p"].items()
        }

        initial_p = [math.log(p) if p > 0 else -math.inf for p in params["initial_p"]]
        transition_p = [
            [math.log(p) if p > 0 else -math.inf for p in l]
            for l in params["transition_p"]
        ]

        return initial_p, transition_p, decoded_emission_p

    def get_emission_p(self, emission_p, status, charactor):
        return emission_p.get((status, charactor), emission_p[(status, "unknown")])

    def mark_status(self, keyword, length):
        path = [[0] * 3 for _ in range(length)]
        path[0] = [
            self.initial_p[i] + self.get_emission_p(self.emission_p, i, keyword[0])
            for i in range(3)
        ]
        back = [[0] * 3 for _ in range(length)]

        for t in range(1, length):
            for j in range(3):
                back[t][j], cur_status_p = max(
                    ((i, path[t - 1][i] + self.transition_p[i][j]) for i in range(3)),
                    key=lambda p: p[1],
                )

                path[t][j] = cur_status_p + self.get_emission_p(
                    self.emission_p, j, keyword[t]
                )

        status = [max((i for i in range(3)), key=lambda i: path[-1][i])]
        for t in range(length - 1, 0, -1):
            status.append(back[t][status[-1]])

        return status[::-1]

    def extract(self, keyword):
        length = len(keyword)
        status = self.mark_status(keyword, length)
        name = []
        pieces = []
        i = 0
        while i < length:
            if status[i] == 0:
                tmp = keyword[i]
                while i + 1 < length and status[i + 1] == 0:
                    tmp += keyword[i + 1]
                    i += 1

                pieces.append(tmp)

            elif status[i] == 1:
                tmp = keyword[i]
                while i + 1 < length and status[i + 1] == 2:
                    tmp += keyword[i + 1]
                    i += 1

                name.append(tmp)

            i += 1

        return name, pieces
