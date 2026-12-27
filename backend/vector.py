# Vector search: ranks movies by how close their meaning is to the query
import numpy as np

class VectorSearch:
    def __init__(self, movie_ids, vectors, model):
        self.movie_ids = movie_ids   # row i of vectors belongs to movie_ids[i]
        self.vectors = vectors
        self.model = model

        self.rows = {}   # movie_id -> its row numbers, in chunk order
        for row, movie_id in enumerate(movie_ids):
            self.rows.setdefault(movie_id, []).append(row)

    def best_chunks(self, query, movie_ids, n):
        """Each movie's n closest chunks, as positions: {movie_id: [2, 0, 5], ...}"""
        query_embedding = self.model.encode(query, normalize_embeddings=True)
        best = {}
        for movie_id in movie_ids:
            scores = self.vectors[self.rows[movie_id]] @ query_embedding
            best[movie_id] = np.argsort(-scores)[:n].tolist()
        return best

    def search(self, query, k=10):
        query_embedding = self.model.encode(query, normalize_embeddings=True)
        scores = self.vectors @ query_embedding

        results, seen = [], set()
        for i in np.argsort(-scores):
            movie_id = self.movie_ids[i]
            if movie_id in seen:
                continue
            seen.add(movie_id)
            properties = (movie_id, float(scores[i]))
            results.append(properties)
            if len(results) == k:
                break
        return results
