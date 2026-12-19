import json
import math


class NameExtractor:
    def __init__(self, keyword):
        self.keyword = keyword
        self.length = len(keyword)

    def get_params(self):
        with open("data/tokenizer/parameters.txt", 'r') as f:
            params = json.load(f)

        decoded_emission_p = {
            tuple(json.loads(key)): math.log(value)
            for key, value in params["emission_p"].items()
        }

        initial_p = [
            math.log(p) if p > 0 else -math.inf
            for p in params["initial_p"]
        ]
        transition_p = [
            [math.log(p) if p > 0 else -math.inf for p in l]
            for l in params["transition_p"]
        ]

        return initial_p, transition_p, decoded_emission_p

    def get_emission_p(self, emission_p, status, charactor):
        return emission_p.get((status, charactor), emission_p[(status, "unknown")])

    def mark_status(self):
        initial_p, transition_p, emission_p = self.get_params()

        path = [[0] * 3 for _ in range(self.length)]
        path[0] = [
            initial_p[i] + self.get_emission_p(emission_p, i, self.keyword[0])
            for i in range(3)
        ]
        back = [[0] * 3 for _ in range(self.length)]

        for t in range(1, self.length):
            for j in range(3):
                back[t][j], cur_status_p = max(((i, path[t - 1][i] + transition_p[i][j]) for i in range(3)), \
                                               key=lambda p: p[1])

                path[t][j] = cur_status_p + self.get_emission_p(emission_p, j, self.keyword[t])

        status = [max((i for i in range(3)), key=lambda i: path[-1][i])]
        for t in range(self.length - 1, 0, -1):
            status.append(back[t][status[-1]])

        return status[::-1]

    def extract(self):
        status = self.mark_status()
        print(status)
        name = []
        pieces = []
        i = 0
        while i < self.length:
            if status[i] == 0:
                tmp = self.keyword[i]
                while i + 1 < self.length and status[i + 1] == 0:
                    tmp += self.keyword[i + 1]
                    i += 1

                pieces.append(tmp)

            elif status[i] == 1:
                tmp = self.keyword[i]
                while i + 1 < self.length and status[i + 1] == 2:
                    tmp += self.keyword[i + 1]
                    i += 1

                name.append(tmp)

            i += 1

        return name, pieces
