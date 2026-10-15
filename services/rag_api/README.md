# RAG API — FRED metadata search

Retrieves candidate FRED series for a claim. The notebook downloads FRED metadata
and fills the Chroma database in `chroma\` (this folder); the API searches it.

Open [explore_fred_metadata.ipynb](explore_fred_metadata.ipynb), select the
`the-antagonist` kernel, and run it with this folder as the working directory.
Use `FRED_API_KEY` or the hidden prompt; do not put the key in a cell.

- `get_popular_series()` returns metadata for the most popular series (1,000 by default).
- `get_series_metadata("UNRATE")` retrieves one series.
- `store = FredVectorStore()` opens the database and loads the model.
- `store.add(series)` embeds titles and notes and upserts them into Chroma.
- `store.search("US unemployment rate")` returns IDs, documents, metadata, and distances
  (lower means closer).

The model is pinned EmbeddingGemma 2, text-only, float32. It loads once per
store; the first use downloads its weights. Chroma persists in `chroma\`
(git-ignored); reruns update matching IDs rather than duplicating them.

Popularity discovery uses [FRED's search endpoint](https://fred.stlouisfed.org/docs/api/fred/series_search.html)
with wildcard series-ID search and descending popularity. Both functions call the
FRED API directly; no FRED client library is needed.

Documents are built as described in [configs/chunking_policy.yaml](../../configs/chunking_policy.yaml):
one per series, notes cleaned by `cleaning.py` and cut to 150 words.

Clear notebook outputs before committing.

## Local API

From the repository root, with the `the-antagonist` environment activated:

```powershell
python -m uvicorn services.rag_api.api:app --port 8001
```

Open http://127.0.0.1:8001/docs to try `POST /search` with
`{"query": "US unemployment rate", "top_k": 5}`. It returns up to `top_k` records
with `id`, `document`, `metadata`, and `distance`. Blank queries and non-positive
`top_k` return 422; fewer indexed records means fewer results, and an empty
database returns `[]`.

The model loads once at startup. The API uses the existing database; populate
it with the notebook first. No FRED API key or separate Chroma server is needed
to search. Keep this local prototype on localhost and use one worker to avoid
loading multiple copies of the model.

## Docker

The image contains the code and its dependencies (`pyproject.toml`, `uv.lock`),
but not the Chroma database or the model weights: both are mounted as volumes.
Populate `chroma\` with the notebook first, and stop any local API that has
the database open. From this folder:

```powershell
docker build -t rag_api .
docker run -p 8001:8001 -v "${PWD}\chroma:/app/services/rag_api/chroma" -v hf-cache:/root/.cache/huggingface rag_api
```

The first start downloads the model (~1 GB) into the `hf-cache` volume; later
starts reuse it. After changing dependencies in `pyproject.toml`, run `uv lock`.
