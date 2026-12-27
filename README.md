# What was that movie?

Describe a film you half remember, and this finds it.

> "man with memory loss tattoos clues on himself" → **Memento** (2000)

It searches the plots of 7,000 films in three ways and shows the results side by side, so you can see where matching words wins and where matching meaning wins. A language model then reads the best five plots, picks the film and quotes the plot as proof, or says it isn't sure.

I built it to learn how retrieval-augmented generation (RAG) works, so BM25, vector search, rank fusion and the evaluation are written by hand instead of using a search library or a vector database.

## How it works

```text
              ┌─> keyword search (BM25) ──> top 100 ─┐
your words ───┤                                      ├─> merge (RRF) ──> rerank top 20 ──> LLM reads top 5 ──> film + quote
              └─> meaning search (vectors) ─> top 100 ┘                                                        or "not sure"
```

| Step | What it does | File |
|---|---|---|
| Text | Cleans the plots, splits them into words and into 150-word chunks | [text.py](backend/text.py) |
| Keyword search | BM25 with an inverted index | [bm25.py](backend/bm25.py) |
| Meaning search | Compares the query with 33,061 chunk vectors from `all-MiniLM-L6-v2` | [vector.py](backend/vector.py) |
| Merge | Reciprocal rank fusion, which uses positions instead of scores | [fusion.py](backend/fusion.py) |
| Rerank | A cross-encoder reads the query together with each film's 3 closest chunks | [rerank.py](backend/rerank.py) |
| Answer | An LLM picks a film. The code rejects the answer if the quote isn't in that film's plot | [generate.py](backend/generate.py) |

The LLM isn't told the film titles, so it has to judge the plots.

## Results

Measured on 20 half-remembered descriptions in [test_queries.json](eval/test_queries.json). Recall@10 is how often the right film is in the top 10. MRR is higher when the right film is nearer the top.

| Method | Recall@10 | MRR |
|---|---|---|
| Meaning search | 0.45 | 0.32 |
| Keyword search | 0.70 | 0.45 |
| Both merged | 0.80 | 0.47 |
| Both merged, then reranked | **0.90** | **0.67** |

The right film reached the LLM's top five for 17 of the 20, and it picked all 17 correctly. For the other three it said "not sure" twice and guessed wrong once. It also refused 6 of 8 [invented plots](eval/invented_queries.json).

With only 20 queries, small differences between scores don't mean much.

## Run it

You need Python 3.14, Node 22.12 or newer, and an [OpenRouter](https://openrouter.ai) API key for the answers. Search works without a key. Run every command from the project folder.

### 1. Install

```bash
git clone https://github.com/Ragin-Bull/what-movie-is-that.git
cd what-movie-is-that
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt jupyter
npm --prefix frontend ci
```

On a Mac, first remove `+cpu` from the torch line in `requirements.txt`. On Windows, use `.venv\Scripts\` instead of `.venv/bin/`.

### 2. Get the data

The plots aren't in this repository. Download the [CMU Movie Summary Corpus](https://www.cs.cmu.edu/~ark/personas/) (48 MB), then run the notebook that picks the 7,000 films:

```bash
mkdir -p data
curl -L https://www.cs.cmu.edu/~ark/personas/data/MovieSummaries.tar.gz | tar -xz -C data
.venv/bin/jupyter nbconvert --to notebook --execute --stdout notebooks/explore.ipynb > /dev/null
```

This creates `data/movies_7k.parquet`.

### 3. Build the search files

```bash
.venv/bin/python backend/build_index.py
```

This turns every chunk into a vector and saves the results in `data/index/`. It took 18 minutes on a laptop without a GPU, and you only do it once.

### 4. Add your key

Create `backend/.env` with this line. Git ignores the file, so it stays on your computer.

```text
OPEN_ROUTER_KEY=your-key-here
```

Answers use a paid model that costs roughly $0.0002 each. To use the free version (50 answers a day), set `LLM_MODEL` when you start the backend, as shown in [Settings](#settings).

### 5. Start it

Start the backend. The first start also downloads two small models.

```bash
.venv/bin/python -m uvicorn api:app --app-dir backend --port 8000
```

Then start the site in a second terminal:

```bash
npm --prefix frontend run dev
```

Open <http://localhost:5173>.

## Run the backend with Docker

Do steps 1 to 4 first, because the image includes the files from `data/`. Your key is never copied into the image.

```bash
docker build -t what-movie .
docker run --rm -p 8000:7860 --env-file backend/.env what-movie
```

Set `OMP_NUM_THREADS` to the number of CPUs the container really has (the default is 2). With too many threads, searches took over 4 times as long.

## Settings

Set these as environment variables when you start the backend. Only the key is also read from `backend/.env`.

| Name | Default | What it does |
|---|---|---|
| `OPEN_ROUTER_KEY` | none | Your OpenRouter key. Without it, search works but there are no answers |
| `LLM_MODEL` | `nvidia/nemotron-3.5-super-vl` | The model that answers. Add `:free` to the end for the free version |
| `DAILY_ANSWERS` | `300` | The most new answers in a day, to limit the cost |
| `ALLOWED_ORIGINS` | none | Websites allowed to call the backend, separated by commas. Needed when the site has its own address |

For example, to use the free model:

```bash
LLM_MODEL=nvidia/nemotron-3.5-super-vl:free .venv/bin/python -m uvicorn api:app --app-dir backend --port 8000
```

When the frontend is hosted separately, set `VITE_API_URL` to the backend's address before building it. See [.env.example](frontend/.env.example).

## API

| Request | Returns |
|---|---|
| `GET /search?q=...&k=5` | The top films from each kind of search |
| `POST /answer` with `{"q": "..."}` | The LLM's pick and its quote, or `null` if it isn't sure |
| `GET /rank?q=...&movie_id=...` | How high one film came in each search |
| `GET /films?title=...` | Films with that text in the title |

With the backend running, <http://localhost:8000/docs> lists them all and lets you try them.

## Check the answers

```bash
.venv/bin/python eval/evaluate_answers.py
```

This scores the LLM on the 20 real descriptions and 8 invented plots. The first run makes 28 paid requests, less than a cent in total. Answers are saved, so running it again is free. The search scores come from [vector.ipynb](notebooks/vector.ipynb). To get the reranked row there, pass `vector=vs_chunks` to `Reranker`, as the API does.

## Project layout

```text
backend/     search, reranking, answers and the API
frontend/    the website (React and Vite)
notebooks/   data preparation and experiments
eval/        test queries and the answer evaluation
data/        the films and search files (not in git)
```

## Known limits

- Plots come from a 2012 copy of Wikipedia, so newer films are missing.
- Short, vague descriptions often fail. "Stuck living one day over and over" ranks *Groundhog Day* 41st.
- The quote is checked, but that only proves the text is in the plot, not that it's the right film.
- There is no limit on how many searches one visitor can make, so add one before putting this online.

## Credits

Plot summaries are from the [CMU Movie Summary Corpus](https://www.cs.cmu.edu/~ark/personas/) (David Bamman, Brendan O'Connor and Noah Smith), taken from Wikipedia and shared under the Creative Commons Attribution-ShareAlike licence.
