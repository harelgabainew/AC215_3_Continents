# Metadata retrieval

The pinned `configs/fred_catalog.json` contains metadata for 1,000 popular FRED
series. Explicit `scripts/refresh_fred_catalog.py` refreshes it using a FRED key;
startup does not call FRED or fetch numerical observations.

Compose runs `python -m services.rag_api.ingest`, then starts this API. Ingestion
embeds metadata in batches of 32 and resumes an incomplete initial index.
A complete index is reused without writes. The collection name includes the
metadata content hash and a hash of the encoder/document policy; earlier
collections are retained in the same volume. No database deletion is needed.

Martin's sentence chunking preserves cleaned notes instead of truncating them.
Each chunk repeats the title, units, frequency and seasonal adjustment. Notes
parts target 120 words, overlap by one sentence when it fits, and never split a
sentence. Chunk IDs are `<series_id>#<number>`; a long sentence may exceed the
target. See `configs/chunking_policy.yaml` and `chunking.py`.

`GET /ready` checks every expected chunk, including later chunks of each series.
Its `count` remains the number of series; `chunk_count` is the number of chunks.
`POST /search` returns distinct series with ID, actual chunk ID, document,
metadata, distance, embedding revision, catalog fingerprint, document version
and match type:

- Explicit catalog ID: exact lookup of the first chunk for that series.
- Reviewed metric name: priority candidate plus semantic neighbors.
- Other text: cosine search, returning each series' closest chunk. Search
  expands its chunk candidate pool until it finds enough distinct series or
  exhausts the index.

`semantic_only: true` bypasses ID/alias shortcuts for evaluation. `POST /embed`
continues to serve normalized query embeddings for the optional series selector.

Exact-ID and alias scores are rule markers, not semantic distances or
probabilities. The main API checks metadata, document policy and revision compatibility before
using a candidate.

## Optional shadow reranker

`reranker.py` can load the trained MiniLM cross-encoder once at startup, on CPU.
It scores the original query against at most the first five returned chunk
documents. The alternative ranking preserves explicit-ID/reviewed-alias priority,
stable ties and the remaining candidates. The `/search` response stays identical:
neither order, cosine distance nor metadata is replaced. `/embed` is unchanged.
`semantic_only` evaluation and zero/one-candidate results skip shadow scoring.

Export the frozen experiment checkpoint from the repository root:

```powershell
uv run --project ml --locked python -m antagonist_ml.training.export_reranker --run experiments/harel/semantic-grounding-2026-10/runs/retrieval
```

This requires the existing trained checkpoint. On a fresh checkout, reproduce it
using the [experiment instructions](../../experiments/harel/semantic-grounding-2026-10/README.md#files-and-reproduction).
Exports refuse to overwrite an existing artifact. The complete weights/tokenizer/
configuration and manifest go into ignored `artifacts/series-reranker-v1/`.
Every file is hashed; runtime validates the catalog, embedding revision,
document policy and inference settings before loading with local files only.
The manifest is written last, so incomplete exports cannot load.

Set these entries in root `.env`:

```dotenv
RERANKER_MODE=shadow
RERANKER_MODEL_PATH=/app/artifacts/series-reranker-v1
```

For an already running, fully ingested stack:

```powershell
docker compose build rag_api
docker compose up -d --no-deps rag_api
Invoke-RestMethod http://127.0.0.1:8001/ready
docker compose logs rag_api | Select-String reranker_shadow
```

Compose mounts artifacts read-only. `/ready.reranker` reports mode, availability,
model version, a sanitized load-error type, and process-local comparison/failure/
busy/skip counts. Missing or incompatible shadow weights leave ordinary retrieval
available and report `available: false`; index readiness still fails for an
incomplete index. An invalid mode is a configuration error. There is no active
selection mode in this implementation.

Structured logs include a query SHA-256, candidate IDs, proposed order, scores,
model version and scoring time; they omit the original claim and exception text.
One shadow inference may run at a time. Overlapping calls skip it rather than
queue; a scoring error returns ordinary retrieval and increments `failed`.
Successful shadow calls still add synchronous scoring time; this is not a hard
execution deadline or a claim of zero latency impact.

Rollback: set `RERANKER_MODE=off` and recreate only `rag_api` with the command
above. The model then does not load. Retain artifacts and Chroma volumes.
No re-embedding or index rebuild is needed. See the
[integration validation](../../docs/milestones/ms2/reranker-shadow.md) for actual
container/evidence tests and current limitations.

From the repository root:

```powershell
docker compose up --build -d
docker compose --profile test run --build --rm rag-tests
```

Volumes: `the-antagonist_chroma` for metadata/documents/embeddings,
`the-antagonist_hf-cache` for model files. Search and ingestion need no API key;
only explicit metadata refresh and live numerical analysis need it.

The exploration notebook remains available; its local database is separate from
the Docker volume. A manually changed catalog requires new generated examples,
reviewed semantic checks and a rebuilt image. See the
[root quickstart](../../README.md) and [validation report](../../docs/milestones/ms2/fred-1000-expansion.md).

Live verification still uses `services/api/.../observations.py`, including exact
date windows, decimal validation and consistent FRED realtime intervals. The
proposed RAG `/data` endpoint is deferred; `fred.get_data` remains only an
exploration-notebook helper and is not used by verification or training.
The root `.env` supplies `FRED_API_KEY` to the analysis API, not to RAG ingestion.

For a running stack, stop the services before ingestion opens the shared Chroma
volume, then start the new images:

```powershell
docker compose down
docker compose up --build -d
```

Do not use `down -v`: retaining the volumes preserves the previous index and
cached model weights. A subsequent ingestion reuses the completed chunk index.
The change preserves metadata and encoder fingerprints used by the model
artifacts; no model retraining is required solely for this document-format change.
Retrieval-quality improvement still requires a controlled recall comparison.
