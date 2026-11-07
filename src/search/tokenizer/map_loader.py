
class MapLoader:
    def __init__(self, filename):
        with open(filename, 'r') as f:
            content = f.read()

        mp = set(content.split(','))

        self.mp = mp
        self.max_length = max(mp, key= lambda token: len(token))
