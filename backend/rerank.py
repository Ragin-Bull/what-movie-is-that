# Reranker: re-sorts the best candidates by reading the query and chunk together

class Reranker:
    def __init__(self, engine, chunks_by_movie, model, depth=20, vector=None, per_movie=3):
        self.engine = engine
        self.chunks_by_movie = chunks_by_movie
        self.model = model
        self.depth = depth
        # With a VectorSearch, only each movie's per_movie closest chunks are read. Without one, all are.
        self.vector = vector
        self.per_movie = per_movie

    def search(self, query, k=10):
        return [(movie_id, score) for movie_id, score, _ in self.search_with_chunks(query, k)]

    def search_with_chunks(self, query, k=10):
        """Like search(), but also returns each movie's best chunk: [(movie_id, score, chunk), ...]"""
        candidates = [movie_id for movie_id, _ in self.engine.search(query, self.depth)]
        if self.vector:
            closest = self.vector.best_chunks(query, candidates, self.per_movie)

        pairs = []
        pair_movie_ids = []
        for movie_id in candidates:
            chunks = self.chunks_by_movie[movie_id]
            if self.vector:
                chunks = [chunks[i] for i in closest[movie_id]]
            for chunk in chunks:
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
