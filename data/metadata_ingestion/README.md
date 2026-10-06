# FRED metadata and search

Open [explore_fred_metadata.ipynb](explore_fred_metadata.ipynb), select the
`the-antagonist` kernel, and run it with this folder as the working directory.
Use `FRED_API_KEY` or the hidden prompt; do not put the key in a cell.

- `get_popular_series()` returns metadata for the top 50 series.
- `get_series_metadata("UNRATE")` retrieves one series through `fredapi`.
- `store = FredVectorStore()` opens the database and loads the model.
- `store.add(series)` embeds titles and notes and upserts them into Chroma.
- `store.search("US unemployment rate")` returns IDs, documents, metadata, and distances
  (lower means closer).

The model is pinned EmbeddingGemma 2, text-only, CPU float32. It loads once per
store; the first use downloads its weights. Chroma persists in `data\chroma`
(git-ignored); reruns update matching IDs rather than duplicating them.

Popularity discovery uses [FRED's search endpoint](https://fred.stlouisfed.org/docs/api/fred/series_search.html)
with wildcard series-ID search and descending popularity. A direct request is
needed because `fredapi` does not expose that search parameter.

Clear notebook outputs before committing.

## Local API

From the repository root, with the `the-antagonist` environment activated:

```powershell
python -m uvicorn data.metadata_ingestion.api:app --port 8001
```

Open http://127.0.0.1:8001/docs to try:

- `POST /search` with `{"query": "US unemployment rate", "top_k": 5}`.
  Returns up to `top_k` records with `id`, `document`, `metadata`, and `distance`.
  Blank queries and non-positive `top_k` return 422; fewer indexed records means
  fewer results, and an empty database returns `[]`.
- `GET /series/UNRATE` returns the stored record, or 404 if it is not indexed.

The model loads once at startup. The API uses the existing database; populate
it with the notebook first. No FRED API key or separate Chroma server is needed
to search. Keep this local prototype on localhost and use one worker to avoid
loading multiple copies of the model.
