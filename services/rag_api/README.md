# RAG API — FRED metadata search

Retrieves candidate FRED series for a claim. One Docker image does two jobs:

- **Ingestion** (`ingest.py`) downloads metadata for the most popular FRED series,
  embeds it, and stores it in a Chroma database. It runs once, then exits.
- **API** (`api.py`) searches that database (`POST /search`) and fetches a
  series' observations live from FRED (`GET /data`). It keeps running.

## How it works

```
                     FRED API
                   ▲          ▲
  metadata (once)  │          │  observations (per request, never stored)
                   │          │
      ┌────────────┴──┐    ┌──┴─────────────┐
      │  ingestion    │    │  API  :8001    │
      │  container    │    │  container     │
      └──────┬────────┘    └──┬─────────────┘
       writes│                │reads
             ▼                ▼
     services/rag_api/chroma/   (bind mount: the Chroma database)
     hf-cache                   (named volume: the model weights)
```

The image holds only the code and its locked dependencies (`pyproject.toml`,
`uv.lock`, CPU-only PyTorch). Everything else comes in when a container starts:

| What | How it gets in | Why |
| --- | --- | --- |
| Chroma database | Bind mount of `chroma\` (this folder, git-ignored) at `/app/services/rag_api/chroma` | Survives containers; the ingestion writes it, the API reads it |
| Model weights | Named volume `hf-cache` at `/root/.cache/huggingface` | Downloaded once (~1 GB), reused by both containers |
| FRED key | `--env-file .env` | Never stored in the image or in git |

Both containers use the same embedding model (below) and the same document
builder, so search queries and stored series are embedded the same way.
Chroma is the only stored data; observations are never saved (D14).

## Chunking

Each series' notes are cleaned by `cleaning.py`, then split at sentence
boundaries into chunks of at most 120 words, overlapping by one sentence.
Every chunk starts with the series' title, units, frequency, and seasonal
adjustment, so it always says which series it describes. Chunk IDs are
`<series id>#<number>` (e.g. `UNRATE#0`); short notes give a single chunk.

A search returns `top_k` **distinct series**, not `top_k` chunks: each series
appears once, with its closest chunk. Details and reasons are in
[configs/chunking_policy.yaml](../../configs/chunking_policy.yaml).

Chroma runs embedded inside each container, not as a server, so **only one
container may have the database open at a time**: stop the API before ingesting.

## Embedding model

We currently use Google's [EmbeddingGemma 2](https://huggingface.co/google/embeddinggemma-2)
(`google/embeddinggemma-2`), pinned to one revision in `chroma_store.py`.
We chose it because it runs on a regular CPU: the image installs CPU-only
PyTorch and needs no GPU.

The model is multimodal, but we load only its text part: the vision and audio
weights are skipped, which cuts it from 744M to 271M parameters. It runs in
float32. This choice may change; switching models changes every stored vector,
so the database must then be rebuilt with the ingestion.

## Data versioning (why there is no DVC yet)

We do not version data with DVC, because there is little data to version yet:

- **One source.** FRED is currently our only data source.
- **No stored time series.** We store only series metadata, never the
  observations (D14). FRED revises past values periodically, so keeping a local
  copy current would mean updating old points, not just appending new ones.
  The API fetches observations live from FRED instead.
- **Point-in-time data already exists upstream.** The Federal Reserve Bank of
  St. Louis also runs [ALFRED](https://alfred.stlouisfed.org/), the same data
  as FRED but point in time: it returns a series as it was on any past date.
  If we ever need past versions of the values, we can fetch them from ALFRED
  rather than store them ourselves. (Point-in-time claims are out of scope for now, D14.)

What could justify data versioning later is the processing *we* add on top of FRED:

- **Metadata cleaning.** During ingestion, `cleaning.py` strips text from the
  series notes that adds no relevant information (copyright and licensing
  notices, contact and "for more information" sentences, links, HTML tags)
  before embedding. Changing those rules changes the stored documents.
- **The embedding model.** Using a different model changes every vector.

For now, the database is rebuilt from code: the cleaning rules and the pinned
model are in git, and the ingestion reruns them. A rebuild uses FRED's metadata
as it is on that day, so it is not guaranteed to be identical to an earlier build.

## Setup

Run everything from this folder (`services\rag_api`), in PowerShell. In cmd,
write `%cd%` instead of `${PWD}`.

**1. FRED key.** Create `.env` here with one line, `FRED_API_KEY=<your key>`
([get one](https://fred.stlouisfed.org/docs/api/api_key.html)). Git and Docker
ignore this file.

**2. Build the image.**

```powershell
docker build -t rag_api .
```

**3. Fill the database.** About 4 minutes for 1,000 series on CPU; the first run
also downloads the model.

```powershell
docker run --rm --env-file .env -v "${PWD}\chroma:/app/services/rag_api/chroma" -v hf-cache:/root/.cache/huggingface rag_api python -m services.rag_api.ingest --limit 1000
```

`--limit` is the number of series, 1,000 at most (FRED's limit). Series are
upserted by ID, so a rerun refreshes the data instead of duplicating it.

**4. Start the API.**

```powershell
docker run --rm --name rag_api -p 8001:8001 --env-file .env -v "${PWD}\chroma:/app/services/rag_api/chroma" -v hf-cache:/root/.cache/huggingface rag_api
```

Wait for `Application startup complete` (the model loads once, at startup),
then open http://127.0.0.1:8001/docs to try the endpoints.

**To refresh the data later:** `docker stop rag_api`, rerun step 3, then step 4.
**After changing dependencies** in `pyproject.toml`: run `uv lock`, then rebuild (step 2).

## Endpoints

- `POST /search` with `{"query": "US unemployment rate", "top_k": 5}` returns up to
  `top_k` distinct series with `id` (series), `chunk_id`, `document` (the closest
  chunk), `metadata`, and `distance` (lower means closer). Blank queries and non-positive `top_k` return 422; an empty database
  returns `[]`. Needs no FRED key.
- `GET /data/UNRATE?start=2023-01-01&end=2023-12-01` returns the observations,
  fetched from FRED now and never stored (D14). Missing values are `null`, never 0;
  `retrieved_at` and FRED's `realtime_start`/`realtime_end` record which revision
  was served. Bad dates return 422; an unknown series returns FRED's 400 reason.

The API runs one worker, so the model is loaded only once.

## Notebook

[explore_fred_metadata.ipynb](explore_fred_metadata.ipynb) is for exploring FRED
and the database outside Docker, with the `the-antagonist` kernel. It runs the
same ingestion (`ingest.main()`) on the same `chroma\` folder, so stop the API
container first. It asks for the key with a hidden prompt; never put the key in
a cell. Clear outputs before committing.
