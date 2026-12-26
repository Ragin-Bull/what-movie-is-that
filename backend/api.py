# The API: loads the saved indexes once, then answers searches for the frontend
import os
from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sentence_transformers import SentenceTransformer

from bm25 import BM25
from fusion import HybridSearch
from text import clean_text, tokenize_text
from vector import VectorSearch

DATA = Path(__file__).resolve().parent.parent / "data"
movies = {}    # movie_id -> {movie_id, title, year, plot}
engines = {}   # keyword, vector, combined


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

    chunk_ids = pd.read_parquet(DATA / "index" / "chunks.parquet")["movie_id"].tolist()
    chunk_vectors = np.load(DATA / "index" / "chunk_vectors.npy")
    model = SentenceTransformer("all-MiniLM-L6-v2")

    engines["keyword"] = BM25(list(movies), [tokenize_text(m["plot"]) for m in movies.values()])
    engines["vector"] = VectorSearch(chunk_ids, chunk_vectors, model)
    engines["combined"] = HybridSearch([engines["keyword"], engines["vector"]])
    yield


app = FastAPI(title="What was that movie?", lifespan=lifespan)

# Which websites may call this API, e.g. ALLOWED_ORIGINS=https://my-app.vercel.app
origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET"])

SearchText = Query(min_length=1, max_length=500)


@app.get("/search")
def search(q: str = SearchText, k: int = Query(5, ge=1, le=50)):
    """The top k movies from each method."""
    results = {
        name: [{**movies[movie_id], "score": score} for movie_id, score in engine.search(q, k)]
        for name, engine in engines.items()
    }
    return {"total_films": len(movies), **results}


@app.get("/rank")
def rank(movie_id: int, q: str = SearchText):
    """Where one movie came in each method. None means that method didn't find it."""
    if movie_id not in movies:
        raise HTTPException(404, "No film with that ID")

    ranks = {}
    for name, engine in engines.items():
        found = [found_id for found_id, _ in engine.search(q, len(movies))]
        ranks[name] = found.index(movie_id) + 1 if movie_id in found else None
    return ranks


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
