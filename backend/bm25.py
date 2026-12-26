# Keyword search: ranks movies by the words they share with the query
import math
from collections import Counter, defaultdict
from text import tokenize_text


class BM25:
    def __init__(self, movie_ids, token_lists, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.index = defaultdict(dict) # {"word": {"movie_id": tf, ..other movies_ids} ...]}
        self.doc_len = {}

        for movie_id, tokens in zip(movie_ids, token_lists):
            self.doc_len[movie_id] = len(tokens)
            for word, tf in Counter(tokens).items():
                self.index[word][movie_id] = tf

        self.N = len(self.doc_len)
        self.avgdl = sum(self.doc_len.values()) / self.N

    def idf(self, word):
        n = len(self.index.get(word, {}))
        return math.log(1 + (self.N - n + 0.5) / (n + 0.5))

    def search(self, query, k=10):
        scores = defaultdict(float)
        purified_text = tokenize_text(query)

        for word in purified_text:
            if word not in self.index:
                continue

            idf = self.idf(word)

            for movie_id, tf in self.index[word].items():
                length_norm = 1 - self.b + self.b * self.doc_len[movie_id] / self.avgdl
                scores[movie_id] += idf * tf * (self.k1 + 1) / (tf + self.k1 * length_norm)

        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        return ranked[:k]
