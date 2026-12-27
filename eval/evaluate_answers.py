"""Stage 8 evaluation: does the LLM pick the right film, and refuse when it should?

Run from the project folder:  .venv/bin/python eval/evaluate_answers.py

Every answer is saved in data/answers.json, so running this again costs nothing.
A saved answer is reused until the model, its hosts, the prompt or the plots shown to it change.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "backend"))

from fastapi.testclient import TestClient

from api import app, engines, movies
from generate import HOSTS, MODEL, LLMError, ask_llm, build_messages, generate_answer

SAVED = ROOT / "data" / "answers.json"
SHOWN = 5   # how many films the LLM sees
saved = json.loads(SAVED.read_text()) if SAVED.exists() else {}


def ask_and_save(messages):
    key = hashlib.sha256(json.dumps([MODEL, HOSTS, messages]).encode()).hexdigest()
    if key not in saved:
        time.sleep(3)   # free models allow 20 requests a minute
        saved[key] = ask_llm(messages)
        SAVED.write_text(json.dumps(saved, indent=1))
    return saved[key]


def run(query):
    found = engines["reranker"].search_with_chunks(query, SHOWN)
    candidates = [(movie_id, chunk) for movie_id, _, chunk in found]
    return [movie_id for movie_id, _ in candidates], generate_answer(query, candidates, ask_and_save)


def judge(answer, shown, correct_id):
    """correct_id is None for invented plots."""
    if answer["status"] != "found":
        missed = correct_id in shown
        return "MISSED IT" if missed else "rightly unsure"
    return "right film" if answer["movie_id"] == correct_id else "WRONG FILM"


def report(query, correct_id, counts):
    shown, answer = run(query)
    verdict = judge(answer, shown, correct_id)
    counts[verdict] = counts.get(verdict, 0) + 1

    print(f"\n{verdict:15} {query}")
    if correct_id:
        place = shown.index(correct_id) + 1 if correct_id in shown else f"not in the top {SHOWN}"
        print(f"  wanted: {movies[correct_id]['title']} (search rank: {place})")
    picked = movies[answer["movie_id"]]["title"] if answer["movie_id"] else "-"
    print(f"  answer: {answer['status']}, {picked}\n  reason: {answer['reason']}\n  quote:  {answer['quote']}")


def main():
    real, invented = {}, {}
    with TestClient(app):   # runs the API's startup, which loads the indexes and models
        for q in json.loads((ROOT / "eval" / "test_queries.json").read_text()):
            report(q["query"], q["movie_id"], real)
        for query in json.loads((ROOT / "eval" / "invented_queries.json").read_text()):
            report(query, None, invented)

    print(f"\n{MODEL}\nReal films:     {real}\nInvented plots: {invented}")


if __name__ == "__main__":
    try:
        main()
    except LLMError as error:
        sys.exit(f"\nStopped: {error}\nFinished answers are saved. Run this again to continue.")
