
def evaluate(search_fn, queries, k=10):
    recall_total = 0
    rr_total = 0

    for query in queries:
        ids = [movie_id for movie_id, _ in search_fn(query["query"], k)]
        correct_id = query["movie_id"]

        if correct_id in ids:
            rank = ids.index(correct_id) + 1   # ranks start from 1
            recall_total += 1
            rr_total += 1 / rank

    n = len(queries)
    return recall_total / n, rr_total / n



