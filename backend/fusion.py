# Hybrid search: combines ranked lists using positions, not scores

def rrf(ranked_lists, c=60):
    scores = {}
    for ranked in ranked_lists:
        for rank, (movie_id, _) in enumerate(ranked, start=1):
            scores[movie_id] = scores.get(movie_id, 0) + 1 / (c + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)


class HybridSearch:
    def __init__(self, engines, depth=100):
        self.engines = engines
        self.depth = depth

    def search(self, query, k=10):
        lists = [engine.search(query, self.depth) for engine in self.engines]
        return rrf(lists)[:k]