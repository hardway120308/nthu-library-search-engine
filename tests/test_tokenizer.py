from search.tokenizer.map_loader import MapLoader
from search.tokenizer.tokenizer import Tokenizer

if __name__ == "__main__":
    dictionary = MapLoader("data/tokenizer/cassotis_tc.txt")
    t = Tokenizer(dictionary.mp, dictionary.max_length)
    print(t.tokenize("黃聖翔和陳恆勤與廖祥羽在寫胡敏君出的作業"))
