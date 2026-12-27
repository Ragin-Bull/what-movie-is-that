# The API: loads the saved indexes once, then answers searches for the frontend
import os
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sentence_transformers import CrossEncoder, SentenceTransformer

from bm25 import BM25
from fusion import HybridSearch
from rerank import Reranker
from text import clean_text, tokenize_text
from vector import VectorSearch

DATA = Path(__file__).resolve().parent.parent / "data"
movies = {}    # movie_id -> {movie_id, title, year, plot}
engines = {}   # keyword, vector, hybrid, reranker

RERANK_DEPTH = 20   # depth 50 scored slightly better but took over twice as long


@asynccontextmanager
async def lifespan(app):
    df = pd.read_parquet(DATA / "movies_7k.parquet")
    for row in df.itertuples():
        year = None if pd.isna(row.year) else str(row.year)
        movies[row.movie_id] = {
            "movie_id": row.movie_id,
            "title": row.title,
            "year": year,
            "plot": clean_text(row.plot),
        }

    chunks = pd.read_parquet(DATA / "index" / "chunks.parquet")
    chunks_by_movie = chunks.groupby("movie_id")["chunk"].apply(list).to_dict()
    chunk_vectors = np.load(DATA / "index" / "chunk_vectors.npy")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L6-v2")

    engines["keyword"] = BM25(list(movies), [tokenize_text(m["plot"]) for m in movies.values()])
    engines["vector"] = VectorSearch(chunks["movie_id"].tolist(), chunk_vectors, model)
    engines["hybrid"] = HybridSearch([engines["keyword"], engines["vector"]])
    engines["reranker"] = Reranker(engines["hybrid"], chunks_by_movie, cross_encoder, RERANK_DEPTH)
    yield


app = FastAPI(title="What was that movie?", lifespan=lifespan)

# Which websites may call this API, e.g. ALLOWED_ORIGINS=https://my-app.vercel.app
origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET"])

SearchText = Query(min_length=1, max_length=500)


@lru_cache(maxsize=256)
def reranked(q):
    """Reranking takes seconds, so remember it: /rank often follows /search with the same query."""
    return tuple(engines["reranker"].search(q, RERANK_DEPTH))


def position(movie_id, results):
    ids = [found_id for found_id, _ in results]
    return ids.index(movie_id) + 1 if movie_id in ids else None


@app.get("/search")
def search(q: str = SearchText, k: int = Query(5, ge=1, le=RERANK_DEPTH)):
    """The top k movies from each method."""
    results = {
        "keyword": engines["keyword"].search(q, k),
        "vector": engines["vector"].search(q, k),
        "combined": reranked(q)[:k],
    }
    return {
        "total_films": len(movies),
        **{
            name: [{**movies[movie_id], "score": score} for movie_id, score in found]
            for name, found in results.items()
        },
    }


@app.get("/rank")
def rank(movie_id: int, q: str = SearchText):
    """Where one movie came in each method. None means that method didn't find it."""
    if movie_id not in movies:
        raise HTTPException(404, "No film with that ID")

    everything = len(movies)
    # The reranker only reorders the top 20. Films below that keep their hybrid rank.
    combined = position(movie_id, reranked(q))
    if combined is None:
        combined = position(movie_id, engines["hybrid"].search(q, everything))

    return {
        "keyword": position(movie_id, engines["keyword"].search(q, everything)),
        "vector": position(movie_id, engines["vector"].search(q, everything)),
        "combined": combined,
    }


@app.get("/films")
def films(title: str = Query(min_length=1, max_length=200), limit: int = Query(8, ge=1, le=50)):
    """Films whose title contains the text: exact matches first, then titles starting with it."""
    wanted = title.strip().lower()
    matches = [m for m in movies.values() if wanted in m["title"].lower()]
    matches.sort(key=lambda m: (
        m["title"].lower() != wanted,
        not m["title"].lower().startswith(wanted),
        len(m["title"]),
    ))
    return [{key: m[key] for key in ("movie_id", "title", "year")} for m in matches[:limit]]
