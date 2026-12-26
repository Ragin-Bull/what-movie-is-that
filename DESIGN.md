# What was that movie? Design and build plan

**Goal:** type a half-remembered plot, get the film.
**Learning goal:** build every part of a RAG system by hand, basics first.

RAG has two halves. **Retrieval** finds the right text. **Generation** has an LLM answer using only that text. The original idea covers retrieval only, so stage 8 adds generation.

---

# Part 1: The design

## The two pipelines

```text
OFFLINE: run once, saves files to data/index/

  movies_7k.parquet -> clean -+-> tokenize -> inverted index ----> bm25 files
                              |
                              +-> chunk ----> embed -------------> vector files


ONLINE: runs for every query

                 +-> BM25 search ---> top 100 movies -+
  query ---------+                                    +-> RRF -> rerank -> LLM -> answer
                 +-> vector search -> top 100 movies -+
                        |                             |
                        +---- three columns on screen-+
```

The online side never rebuilds anything. It only loads the saved files.

## Decisions

| Part | Decision | Why |
|---|---|---|
| Data | 7,000 movies in `data/movies_7k.parquet` | Recognisable films, so you can judge results |
| Text searched | Plot only, not title or genres | People using this don't know the title |
| Result unit | One movie, identified by `movie_id` | Titles repeat, IDs don't |
| Cleaning | Remove `{{ }}`, `[[ ]]`, `<ref`, URLs | Over 1,000 plots contain leftovers |
| Tokenizer | Lowercase, remove apostrophes, strip accents, split on anything that isn't a letter or digit | `don't` -> `dont`, `spider-man` -> `spider`, `man`, `1985` stays |
| Stemming, stop words | None in version 1 | Measure first, then test whether they help |
| BM25 | Whole plot, `k1=1.5`, `b=0.75` | Standard defaults. BM25 already adjusts for length |
| Chunks | 150 words, 30 overlap (about 33,000 chunks) | The model reads at most 256 tokens |
| Embedding model | `all-MiniLM-L6-v2`, 384 numbers per chunk | Small, free, runs on a CPU |
| Vector storage | One NumPy array (about 51 MB), no vector database | Small enough to compare against every chunk |
| Similarity | Cosine: normalize once, then dot product | Same ranking, simpler maths |
| Chunks to movies | A movie's score is its best chunk's score | One matching scene is enough |
| Fusion | RRF with constant 60, top 100 from each search | Uses ranks, so score scales don't matter |
| Reranker | Cross-encoder on the top 20, using each movie's best chunk | More accurate, but too slow for all movies |
| Generation | LLM sees the top 5, returns `movie_id`, reason and quote, or "not sure" | Must answer from the plots, not memory |
| API | FastAPI | Simple, and documents itself |

## One rule for all search code

Every search function has the same shape, so they can be swapped, combined and scored:

```python
search(query: str, k: int = 10) -> list[tuple[int, float]]   # [(movie_id, score), ...] best first
```

## Files

```text
backend/
  text.py          clean(), tokenize()             stage 1
  bm25.py          index and search                stage 2
  vector.py        embed, chunk, search            stages 3 and 4
  fusion.py        rrf()                           stage 5
  metrics.py       evaluate()                      stage 6 (already started)
  rerank.py        cross-encoder                   stage 7
  generate.py      prompt and LLM call             stage 8
  build_index.py   runs the offline pipeline       stage 9
  api.py           runs the online pipeline        stage 9
eval/test_queries.json   20 queries, unused until stage 6
data/index/              saved index files, not in git
```

---

# Part 2: The build plan

Finish each stage before starting the next. In every stage: learn the concepts, build, then check.

## Stage 1: Text preparation
**Concepts:** corpus, document, token, vocabulary, normalization, stemming, stop words
1. Write `clean(text)` to remove the leftover markup.
2. Write `tokenize(text)` following the decision above.
3. Run both on all plots. Print the vocabulary size and the 20 most common words.

**Done when:** `tokenize("Don't call Spider-Man in 1985!")` gives `['dont', 'call', 'spider', 'man', 'in', '1985']`, and no cleaned plot contains `{{` or `[[`.
**Explain:** why must plots and queries use the same tokenizer?

## Stage 2: Keyword search
**Concepts:** bag of words, term frequency, document frequency, IDF, TF-IDF, inverted index, BM25, saturation, length normalization
1. Build the inverted index: word -> `{movie_id: count}`.
2. Compute plot lengths, the average length and IDF.
3. Score with TF-IDF first, then change it to BM25 and see what improves.
4. Write `search()`.

**Done when:** scores match your hand calculation on 3 tiny sentences, and rankings look similar to the `rank_bm25` library.
**Explain:** what do `k1` and `b` each control?

## Stage 3: Vector search
**Concepts:** embeddings, dense and sparse vectors, bi-encoder, cosine similarity, normalization, exact nearest neighbour search
1. Embed 5 sentences and compare them by hand with cosine similarity.
2. Embed each whole plot as one vector and save the array.
3. Write `search()` with NumPy.

**Done when:** a paraphrase that shares no words with a plot can still find it.
**Explain:** why does cosine become a dot product after normalizing?

## Stage 4: Chunking
**Concepts:** context limit, truncation, chunk size, overlap, fixed and semantic chunking, max pooling
1. Show the problem: count how many plots go over 256 tokens.
2. Split plots into chunks, embed them, and record each chunk's `movie_id`.
3. Score each movie by its best chunk.

**Done when:** a query about a film's ending finds it with chunks. Compare with stage 3.
**Explain:** what goes wrong if chunks are too small, or too big?

## Stage 5: Hybrid search
**Concepts:** hybrid search, score scales, rank fusion, RRF
1. Write `rrf()` over the two ranked lists.
2. Print keyword, vector and combined results side by side.

**Done when:** your scores match a hand calculation on two short lists.
**Explain:** why not just add the BM25 and cosine scores?

## Stage 6: Retrieval evaluation
**Concepts:** ground truth, precision, recall@k, MRR, nDCG, baselines, overfitting to a test set
1. Finish `evaluate()`. Search returns `(movie_id, score)` pairs, so take the IDs out first.
2. Score BM25, vector without chunks, vector with chunks, and hybrid.
3. Find 5 queries where keyword wins and 5 where vector wins. Write down why.

**Done when:** you have one results table and 10 explained examples.
**Explain:** how can two systems have equal recall but different MRR?

## Stage 7: Better retrieval
**Concepts:** two-stage retrieval, bi-encoder and cross-encoder, query rewriting, HyDE, metadata filtering, approximate search (HNSW, IVF), vector databases
1. Rerank the hybrid top 20 with a cross-encoder.
2. Try one more change: stemming, HyDE, or a year filter.
3. Read about HNSW and vector databases. Work out when you would need one.

**Done when:** each change has a before and after score. Keep only what helps.
**Explain:** why not use the cross-encoder on every movie?

## Stage 8: Generation
**Concepts:** prompt building, context window, grounding, hallucination, citations, structured output, saying "not sure", faithfulness, prompt injection
1. Put the query and the top 5 movies' best chunks into a prompt.
2. Ask for `movie_id`, a reason and a supporting quote, or "not sure".
3. In code, check that the ID was one of the 5 and the quote really is in the plot.
4. Evaluate it: right movie, real quote, and "not sure" for invented plots.

**Done when:** it refuses a made-up plot instead of guessing.
**Explain:** if the final answer is wrong, how do you tell whether retrieval or generation failed?

## Stage 9: Ship it
**Concepts:** offline and online split, latency, model loading, caching, monitoring
1. `build_index.py` creates everything in `data/index/`.
2. `GET /search` returns keyword, vector and combined results. `POST /answer` returns the LLM's answer.
3. Frontend: vibe-coded from the API's JSON.
4. Deploy. Check the host's memory limit and keep the LLM key on the server only.
5. Credit the CMU Movie Summary Corpus (CC BY-SA).

**Done when:** someone else can use it from a public link.
