# The backend only. The frontend is a static site and is hosted separately.
# Build:  docker build -t what-movie .
# Run:    docker run --rm -p 7860:7860 --env-file backend/.env what-movie
FROM python:3.14-slim

# Hugging Face Spaces runs containers as user 1000, so don't rely on being root
RUN useradd --create-home --uid 1000 app
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

USER app

# Both models go into the image, so starting up never waits on, or depends on, a download
RUN python -c "from sentence_transformers import CrossEncoder, SentenceTransformer; \
SentenceTransformer('all-MiniLM-L6-v2'); CrossEncoder('cross-encoder/ms-marco-MiniLM-L6-v2')"
ENV HF_HUB_OFFLINE=1

COPY data ./data
COPY backend ./backend

# Containers often report the whole machine's CPUs, and too many threads make searches several times slower.
# Set this to the number of CPUs the server really gives you.
ENV OMP_NUM_THREADS=2

# OPEN_ROUTER_KEY and ALLOWED_ORIGINS are given when the container starts, never stored in the image
ENV PORT=7860
EXPOSE 7860
CMD ["sh", "-c", "exec uvicorn api:app --app-dir backend --host 0.0.0.0 --port $PORT"]
