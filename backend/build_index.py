"""Offline step: rebuild the search files in data/index/ from data/movies_7k.parquet.

Run from the project folder:  .venv/bin/python backend/build_index.py
It takes about 20 minutes on a laptop without a GPU.
Run it again after changing clean_text(), chunk_text() or the embedding model.
BM25 has no file: the API builds it in memory when it starts.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

from text import chunk_text, clean_text

DATA = Path(__file__).resolve().parent.parent / "data"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"   # must be the model the API uses for queries


def build(movies_file, out):
    df = pd.read_parquet(movies_file)

    movie_ids, chunks = [], []
    for movie_id, plot in zip(df["movie_id"], df["plot"]):
        for chunk in chunk_text(clean_text(plot)):
            movie_ids.append(movie_id)
            chunks.append(chunk)
    print(f"{len(df):,} movies -> {len(chunks):,} chunks")

    model = SentenceTransformer(EMBEDDING_MODEL)
    vectors = model.encode(chunks, normalize_embeddings=True, show_progress_bar=True)

    # Row i of the vectors belongs to row i of the chunks, so always save the two together
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "chunk_vectors.npy", vectors)
    pd.DataFrame({"movie_id": movie_ids, "chunk": chunks}).to_parquet(out / "chunks.parquet", index=False)
    print(f"Saved {vectors.shape[0]:,} vectors and their chunks in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rebuild the search files")
    parser.add_argument("--movies", type=Path, default=DATA / "movies_7k.parquet")
    parser.add_argument("--out", type=Path, default=DATA / "index")
    args = parser.parse_args()
    build(args.movies, args.out)
