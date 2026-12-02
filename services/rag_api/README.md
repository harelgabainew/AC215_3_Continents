# Metadata retrieval

**Phase 6 compatibility and evaluation:** the original v2 checkpoint can now score
reconstructed genuine v2 chunks while returned/grounded documents stay v3.
`legacy-v2-nearest-chunk-1` selects a compatible original chunk for each retrieved
chunk. Hash, tokenizer, catalog and embedding checks remain strict. Actual off /
shadow / active inference showed improvements and regressions; local review uses
**shadow**. Cloud image/configuration and actual search verification are recorded
in the [release record](../../docs/milestones/ms4/documents/RELEASE_RECORD.md). See the
[comparison](../../docs/milestones/ms4/documents/PHASE6_RERANKER_COMPARISON.md).
Structured `reranker_outcome`, `reranker_shadow`, `reranker_active` and
`reranker_unavailable` logs distinguish skips, unavailable capacity and actual
proposed/applied orders without submitted text. Older descriptions below cover
the existing active policy, not a recommendation to promote it.

**MS4 release status, November 21:** Discussion Live reuses this retrieval service.
The approved reranker image is published, but the recorded cloud deployment still
has reranking off. Restoration needs the existing-stack owner and live search
validation; follow the [cloud handoff](../../infra/runbooks/discussion-cloud-handoff.md).
Local/CI checks do not establish cloud activation or new held-out retrieval quality.

The pinned `configs/fred_catalog.json` contains metadata for 1,000 popular FRED
series. Explicit `scripts/refresh_fred_catalog.py` refreshes it using a FRED key;
startup does not call FRED or fetch numerical observations.
The catalog's `stock_flow` labels are for ERE, not for search. They are not
embedded or copied into Chroma metadata. A catalog file change still creates a
new versioned Chroma collection under the existing full-file hash policy.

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

## Cloud deployment and access

The [RAG stack](pulumi/README.md) deploys a private Cloud Run service using the
data stack's image and Chroma VM connection. Its `cloudrun` image bakes in the
frozen embedding model for offline loading; it does not include the trained
cross-encoder checkpoint. The stack defaults `rerankerMode` to `off`, unlike
Compose's `active` default. The
[November 11 deployment record](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
also observed `RERANKER_MODE=off`: metadata retrieval and an API verdict were
checked, not trained-reranker cloud inference.

Cloud Run IAM, not a Firebase middleware inside this service, enforces private
invocation. The API's `RAG_AUTH=google-id-token` obtains a metadata-server ID token
for the HTTPS `RAG_API_URL` audience; the API runtime account needs
`roles/run.invoker`. Local Compose uses its internal HTTP address without that
mode. Do not send Firebase user tokens to this service.

## Reranker releases from Cloud Storage

Status: implemented and covered by offline tests only (fake bucket, metadata
server, model load and the FastAPI test client). It has not run in the cloud, and
no release bucket exists yet.

With `RERANKER_RELEASE_URI` unset (the default) nothing changes: no Google API is
called and the refresh endpoint is disabled. When it is set to `gs://BUCKET` or
`gs://BUCKET/PREFIX` and `RERANKER_MODE` is `shadow` or `active`, the FastAPI
lifespan runs one synchronous check (`ReleaseLoader.refresh()` in
`reranker_release.py`) after the baked model loads and before the port opens, so
an instance that cold-starts from zero serves the current release from its first
request. Nothing runs in the background between
requests, so an idle instance does no background work. Later checks
happen only through the [refresh endpoint](#refreshing-a-running-instance) or at
the next instance start. An invalid URI stops startup, like an invalid mode.

Startup cost: each socket operation (a connection attempt or one receive) times
out after 30 s, and a check starts no new connection or body read after 60 s
(error code `timeout`). A stalled Cloud Storage or metadata server therefore fails
the check within about 30 s, and a slow download is cut off at roughly 60 to 90 s.
This is not a hard bound: connection setup, response headers and chunk framing
are limited only per operation, so a server that keeps trickling bytes could hold
startup longer, up to the 240 s startup probe. The local load and hash check of
the downloaded model come on top (seconds for MiniLM-sized weights; not measured
in the cloud). A normal check with an unchanged pointer is one small read, and when
the pointer names the manifest already loaded (for example the baked model)
nothing is downloaded. The startup probe allows 240 s, but cold starts were
measured at 50 to 62 s and the API's RAG timeout is 60 s (see
[Startup and probes](pulumi/README.md#startup-and-probes)), so a startup download
makes it more likely that the first request after scale-from-zero exceeds the
API's timeout.

The training pipeline writes the export files under `<uri>/<prefix>/` and then
the pointer, last, as one object:

```json
{"schema": 1, "model_version": "cross-encoder-<16 hex>", "manifest_sha256": "<64 hex>",
 "prefix": "cross-encoder-<16 hex>", "files": ["config.json", "config_sentence_transformers.json",
 "model.safetensors", "modules.json", "sentence_bert_config.json", "tokenizer.json",
 "tokenizer_config.json", "manifest.json"], "pipeline_job": "...", "published_at": "..."}
```

Every pointer field is untrusted. `schema` must be `1`; `model_version` and
`prefix` must be `cross-encoder-<16 hex>`; `manifest_sha256` must be 64 lowercase
hex; `files` must be exactly those eight names. Other fields are ignored, except
that `/ready` shows the last path segment of `pipeline_job`. When the
pointer's `manifest_sha256` differs from the loaded one, the service:

1. downloads `manifest.json` into a new temporary directory and checks its SHA-256
   against the pointer and its `model_version` against the pointer;
2. downloads the other seven files (1 GiB cap for the weights, 32 MiB for each
   other file);
3. loads them with the same `SeriesReranker.load`/`validate_artifact` gate as the
   baked model (catalog fingerprint, embedding revision, document version,
   inference settings, every file hash, version derived from the weights);
4. only then swaps the scorer and deletes the previous release's directory. The
   baked `/app/artifacts/...` directory is never deleted.

Each request takes one reference to the scorer, so a request that is running
during a swap finishes with the model it started with. Any failure (token,
network, HTTP status, invalid pointer, hash mismatch, rejected artifact, load
error) keeps the current scorer: the baked model, the previous release, or none
(retrieval order, labelled `unavailable` in active mode). The temporary download
is removed. A warning `reranker_release_unavailable` records an error code, and
for a load error the exception type. Transient errors (`token_unavailable`,
`network_error`, `http_error`, `not_found`, `unexpected_error`, `timeout`) are
retried on the next refresh or the next instance start. A pointer that was
already rejected returns its stored error without a new download until the
pointer object changes.

Reads use the Cloud Storage JSON API with the Cloud Run metadata-server token. The
service reads named objects only and never lists the bucket. The token is not
logged and is not sent on redirects (redirects are refused) or through
environment proxies. Logs and status contain no exception text, bucket name or
filesystem path.

`/ready.reranker` keeps its existing keys and adds `release`:

```json
{"configured": true, "source": "release", "model_version": "cross-encoder-...",
 "manifest_sha256": "...", "pipeline_job": "<job id>", "loaded_at": "2026-12-01T00:05:00Z",
 "last_checked_at": "2026-12-01T00:10:00Z", "error_type": null}
```

`source` is `image` for the baked model, `release` for a downloaded one and `null`
when no model is loaded; for the baked model `manifest_sha256` is the hash of its
`manifest.json`. `error_type` is the last check's code (`invalid_pointer`,
`manifest_hash_mismatch`, `pointer_mismatch`, `artifact_rejected`,
`release_too_large`, `not_found`, `http_error`, `network_error`,
`token_unavailable`, `timeout`, `unexpected_error`). The top-level `error_type` reports the
baked model's load error; a successful release load clears it.

### Refreshing a running instance

`POST /internal/reranker/refresh` (the request body is ignored) runs the same
check immediately, so the release pipeline can ask for a new release after it
publishes the pointer. It answers 200 with
`{"changed": <true when this call installed a new release>, "release": {...}}`,
where `release` is the same object as `/ready.reranker.release`.

- 404 `{"detail": "Reranker releases are not configured."}` when the loader is not
  configured (mode `off` or no URI) or `RERANKER_REFRESH_INVOKERS` is unset or
  empty, which disables the endpoint.
- `RERANKER_REFRESH_INVOKERS` is a comma-separated list of service-account emails.
  The service is private behind Cloud Run IAM, which verifies the caller's Google
  ID token (audience: the service URL) and forwards it with the signature
  replaced by `SIGNATURE_REMOVED_BY_GOOGLE`. When a request carries both
  `X-Serverless-Authorization` and `Authorization`, Cloud Run checks only the
  first and passes `Authorization` through unchecked, so the service then reads
  only `X-Serverless-Authorization`. It decodes the JWT payload without
  verifying the signature and requires `email` in the list and `email_verified`
  true; otherwise it answers 403
  `{"detail": "Caller is not allowed to refresh the reranker."}`, as it does for a
  missing or malformed header. This relies on Cloud Run IAM being enforced (no
  `allUsers` invoker). It is defence in depth that narrows which of the IAM
  invokers (for example the API's runtime account) may trigger a reload, not the
  primary authentication. The token is never logged.
- Refreshes are serialized with a lock. A call that arrives while a check runs
  waits for it and returns that check's result instead of starting a second
  download. That check may have read the pointer before the caller's publish, so
  the caller compares `release.manifest_sha256` with what it published and calls
  again if they differ.
- The check runs synchronously inside the request (a sync route in FastAPI's
  threadpool), so Cloud Run allocates CPU for it with request-based billing.
  Callers need a client timeout of about 120 s, the service's request timeout.
  If Cloud Run ends a request at 120 s the check still finishes in the
  container; call again and compare `manifest_sha256`.
- Logs: `reranker_refresh_requested` (caller email) and `reranker_refresh_completed`
  (caller, `changed`, `model_version`, `error_type`), plus
  `reranker_release_loaded` and `reranker_release_unavailable`. The request
  middleware logs `request_completed` for the path as for other routes (403 and
  404 at WARNING).

A refresh reaches only the instance that serves it. Other running instances keep
their release until they restart; with scale-to-zero, idle instances are recycled
and new ones load the current pointer at startup. With `maxInstances` 2,
instances can briefly serve different releases.

Limits and trust:

- Whoever can write the release location chooses the served model. The
  `validate_artifact` gate checks compatibility and integrity, not quality or
  approval; the pipeline's MRR@5 gate decides what is published. There is no
  separately approved hash, unlike the image's `RERANKER_MANIFEST_SHA256` build
  check. Keep write access to the pipeline's service account.
- This path loads gated models without the manual image build and parity steps
  of the [cloud handoff](../../infra/runbooks/discussion-cloud-handoff.md). It
  does not replace that runbook's review of the approved v1 image.
- Cloud Run's `/tmp` is in memory. The release files stay there while the release
  serves, next to the baked model and the embedding model. During a swap the old
  and new release files and both loaded models are held at once.
- Each new instance loads the baked model first and then checks the pointer
  before the port opens. Failure keeps the baked model or none.
- Rolling back to the image's model: point `current.json` at a published copy of
  that export and call the refresh endpoint, or remove the URI and redeploy.
  Instances that are not refreshed keep their release until they restart.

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
Reranker compatibility hashes the provider snapshot without the ERE-only
`stock_flow` field. The original v1 bundle still validates against the same
provider metadata; changes to provider data still require a compatible bundle.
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
availability, model/policy versions, sanitized load-error type, counters and
release provenance ([releases from Cloud Storage](#reranker-releases-from-cloud-storage)).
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
[log format](../api/README.md) shared with the analysis API.
JSON lines include `service: "rag_api"`, `severity` and `correlation_id`.
The request logger reuses and echoes a safe `X-Request-ID`, or generates one;
the API forwards its own ID so one trace spans retrieval and analysis.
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
The argument pipeline reuses this retrieval service for extracted claims.
The separate [ERE snapshot runner](../../ml/README.md#offline-ere-pilot) now
acquires numerical histories explicitly; its cloud wrapper is recorded in the
November 11 evidence above. Neither path turns the metadata index into a
time-series dataset.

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
