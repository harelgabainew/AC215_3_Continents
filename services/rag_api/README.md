# Metadata retrieval

The pinned `configs/fred_catalog.json` contains metadata for 1,000 popular FRED
series. Explicit `scripts/refresh_fred_catalog.py` refreshes it using a FRED key;
startup does not call FRED or fetch numerical observations.

Compose starts a `chroma` server, runs `python -m services.rag_api.ingest`, then
starts this API. Ingestion and the API both connect to the server at `CHROMA_URL`
(`http://chroma:8000` in the root `compose.yaml`; change it on both services to
use a hosted server). Without `CHROMA_URL` the store falls back to embedded
Chroma on local disk, which the offline tests use.

Ingestion embeds metadata in batches of 32 and resumes an incomplete initial index.
A complete index is reused without writes. The collection name includes the
metadata content hash and a hash of the encoder/document policy; earlier
collections are retained on the server. No database deletion is needed.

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

`semantic_only: true` bypasses ID/alias shortcuts and reranking for evaluation.
The unused selector-only `/embed` endpoint has been removed.

Exact-ID and alias scores are rule markers, not semantic distances or
probabilities. The main API checks metadata, document policy and revision compatibility before
using a candidate.

## Candidate reranker

`reranker.py` loads the trained MiniLM cross-encoder once at startup, on CPU.
The default `active` mode scores the original query against at most five original
candidate documents and returns their new order. `ranking_policy.py` preserves
exact-ID/reviewed-alias priority, stable ties and the tail beyond five. Explicit
real/nominal dollar wording demotes candidates with opposing dollar units when
both bases are present. Unknown/non-dollar units are not guessed; mixed or
negated requests are left unconstrained. This is a narrow ordering rule, not a
general semantic interpreter.

Every candidate retains its document, metadata and cosine distance. A separate
`reranking` object reports status, model/policy versions, logit, original position
and returned position. Logits are not confidence probabilities. Zero/one-hit
results skip inference. `semantic_only` bypasses it entirely. `shadow` records
proposed rankings while returning original responses; `off` does not load weights.

The immutable checkpoint's manifest records its original v1 evaluation policy.
The runtime policy is separately versioned as `preserve-rules-dollar-basis-v2`;
the weights and manifest are unchanged. Never rewrite an old checkpoint manifest
to imply retraining.

On a fresh checkout, restore the existing private release using the
[checksum-verified handoff instructions](../../docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).
This restores the selected checkpoint without retraining.

For development with an existing completed experiment run, export its checkpoint
from the repository root:

```powershell
uv run --project ml --locked python -m antagonist_ml.training.export_reranker --run experiments/harel/semantic-grounding-2026-10/runs/retrieval
```

This export command requires the existing trained checkpoint. Training another
run is a separate operation using the
[locked training workflow](../../experiments/harel/semantic-grounding-2026-10/TRAINING.md).
Exports refuse to overwrite an existing artifact. The complete weights/tokenizer/
configuration and manifest go into ignored `artifacts/series-reranker-v1/`.
Every file is hashed; runtime validates the catalog, embedding revision,
document policy and inference settings before loading with local files only.
The manifest is written last, so incomplete exports cannot load.

Set these entries in root `.env`:

```dotenv
RERANKER_MODE=active
RERANKER_MODEL_PATH=/app/artifacts/series-reranker-v1
```

For an already running, fully ingested stack:

```powershell
docker compose build rag_api
docker compose up -d --no-deps rag_api
Invoke-RestMethod http://127.0.0.1:8001/ready
docker compose logs rag_api | Select-String reranker_active
```

Compose mounts artifacts read-only into RAG only. `/ready.reranker` reports mode,
availability, model/policy versions, sanitized load-error type and counters.
Missing/incompatible weights keep ordinary retrieval available, report
`available: false` and label active responses `unavailable`. A fresh checkout
therefore runs without neural reranking until a compatible checkpoint is restored
or exported. An
invalid mode remains a startup configuration error. Index readiness still fails
for an incomplete index.

Structured logs contain a query hash, candidate IDs, proposed order, scores,
model/policy versions and scoring time; no original claim or exception text.
Each search also logs `search_completed` (query hash and length, returned IDs,
match types, distances, retrieval and rerank time). See the
[log format](../api/README.md#logs) shared with the analysis API.
One inference runs at a time. Active calls wait at most two seconds for the lock;
on contention they return original candidates with `busy`. Shadow calls skip
immediately when busy. An inference exception returns original candidates with
`failed`. The queue wait is bounded; running inference has no hard cancellation
deadline. The API warns about fallback. Check counters when assessing capacity.

Rollback: set `RERANKER_MODE=off` and recreate only `rag_api` using the command
above. No re-embedding, retraining or index rebuild is needed. See
[active validation](../../docs/milestones/ms2/reranker-active.md) and
[historical shadow validation](../../docs/milestones/ms2/reranker-shadow.md).

From the repository root:

```powershell
docker compose up --build -d
docker compose --profile test run --build --rm rag-tests
```

Volumes: `the-antagonist_chroma` (mounted only in the `chroma` server, at `/data`)
for metadata/documents/embeddings, `the-antagonist_hf-cache` for model files. Search and ingestion need no API key;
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
The [MS3 plan](../../docs/milestones/ms3/PLAN_ms3_v2.md) reuses this retrieval
service for extracted claims and proposes separate numerical-history acquisition
for ERE. It does not turn the current metadata index into a time-series dataset.

Ingestion writes through the Chroma server, so it no longer needs exclusive
access to the volume. To pick up new images:

```powershell
docker compose down
docker compose up --build -d
```

Do not use `down -v`: retaining the volumes preserves the previous index and
cached model weights. A subsequent ingestion reuses the completed chunk index.
The change preserves metadata and encoder fingerprints used by the model
artifacts; no model retraining is required solely for this document-format change.
Retrieval-quality improvement still requires a controlled recall comparison.
