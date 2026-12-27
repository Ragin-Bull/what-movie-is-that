# Reranker: re-sorts the best candidates by reading the query and chunk together

class Reranker:
    def __init__(self, engine, chunks_by_movie, model, depth=20):
        self.engine = engine
        self.chunks_by_movie = chunks_by_movie
        self.model = model
        self.depth = depth

    def search(self, query, k=10):
        return [(movie_id, score) for movie_id, score, _ in self.search_with_chunks(query, k)]

    def search_with_chunks(self, query, k=10):
        """Like search(), but also returns each movie's best chunk: [(movie_id, score, chunk), ...]"""
        candidates = self.engine.search(query, self.depth)

        pairs = []
        pair_movie_ids = []
        for movie_id, _ in candidates:
            for chunk in self.chunks_by_movie[movie_id]:
                pairs.append((query, chunk))
                pair_movie_ids.append(movie_id)

        if not pairs:
            return []

        scores = self.model.predict(pairs)

        best = {}   # movie_id -> (highest score so far, the chunk that got it)
        for movie_id, score, (_, chunk) in zip(pair_movie_ids, scores, pairs):
            if movie_id not in best or score > best[movie_id][0]:
                best[movie_id] = (float(score), chunk)

        ranked = sorted(best.items(), key=lambda item: item[1][0], reverse=True)
        return [(movie_id, score, chunk) for movie_id, (score, chunk) in ranked[:k]]
