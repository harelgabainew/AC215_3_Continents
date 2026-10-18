# The Antagonist: current technical architecture

**Audience:** Harel and the project team. **Updated through:** active candidate reranking and classifier retirement, October 18, 2026. Earlier frontend validation is linked in section 10.

This document explains the system that is implemented. Read the companion [pipeline logic and flow](claim-verification-flow.md) to follow one claim through it. Counts and recorded results below describe this code baseline and its saved evidence; they are not a new live-service check.

**Jump to:** [Architecture diagram](#2-runtime-architecture) · [Stored data](#3-what-data-is-stored-and-where) · [Models](#5-the-models-have-different-jobs) · [Docker and startup](#6-containers-connections-and-startup) · [Interfaces](#7-interfaces-and-response-structure) · [Supported scope](#9-implemented-scope-and-current-limits).

## 1. What we have built

The Antagonist checks a bounded set of quantitative economic claims against FRED data. A user submits a statement, the system identifies the economic series and dates, fetches the required numbers, calculates whether the statement holds, and shows the evidence.

There are three central responsibilities:

| Question | Component that answers it | Example |
|---|---|---|
| Which economic series could the user mean? | Metadata retrieval, followed by claim grounding | “U.S. unemployment rate” means `UNRATE` |
| What were its values on the required dates? | The analysis API's FRED observation client | Retrieve May and June 2024 |
| Does the stated comparison hold? | The deterministic verifier | Check whether June's value is greater than May's |

**The deterministic verifier supplies the displayed verdict.** MiniLM reorders metadata candidates before grounding; it has no verdict authority.

The repository calls the metadata service “RAG.” In the current implementation, it retrieves series descriptions using embeddings and Chroma. There is no generative LLM in the claim-to-verdict path: interpretation uses exact-ID/reviewed-alias rules, calculations use explicit code, and explanations are built from those calculations.

### Terms used in this document

| Term | Plain-English meaning |
|---|---|
| Series | One economic measurement tracked over time, such as unemployment |
| Metadata | The description of a series: title, units, frequency, adjustment and notes |
| Observation | One numerical value for one series on one date |
| Embedding | A numerical representation of text used to find similar descriptions |
| Grounding | Turning the user's sentence into a precise series, dates and calculation |
| Deterministic | The same interpreted claim and evidence produce the same result under the same policy |
| Reranker | A model that scores query/document pairs to reorder retrieved candidates |
| Provenance | Information showing where evidence came from and how it was processed |

## 2. Runtime architecture

```mermaid
flowchart TB
    USER["User's browser<br/>React interface"]
    WEB["Web container<br/>Nginx: static files and API proxy"]
    API["Analysis API container<br/>Rule grounding, FRED client, verifier"]
    RAG["Metadata RAG container<br/>Embedding model, search<br/>Active MiniLM reranker"]
    INDEX[("Persistent Chroma<br/>Metadata chunks and vectors")]
    FRED["External FRED API<br/>Numerical observations"]
    ART[("Local MiniLM checkpoint<br/>Weights, tokenizer and manifest")]

    USER -->|"HTTP requests"| WEB
    WEB -->|"/api/*"| API
    API <-->|"Reranked series candidates"| RAG
    RAG -->|"Read indexed metadata"| INDEX
    ART -->|"Read-only MiniLM checkpoint"| RAG
    API <-->|"Required observation dates only"| FRED
```

The browser communicates with the web container on one origin. Nginx forwards `/api/` requests to the analysis API. That API coordinates the work and returns one structured response.

Chroma is an embedded persistent store opened by the RAG process. There is no separate Chroma server container. Rule grounding and numerical verification run inside the analysis API. MiniLM inference runs inside RAG; no additional HTTP service is needed.

### Components and their boundaries

| Component | Responsibility and output | Main implementation |
|---|---|---|
| Frontend | Collect a claim; show interpretation, verdict, observations, calculation and provenance | [Workspace](../../apps/web/features/workspace/Workspace.tsx), [live review model](../../apps/web/features/review/model.ts) |
| Web proxy | Serve the built React app and forward API requests | [Nginx configuration](../../apps/web/nginx.conf) |
| Analysis orchestrator | Coordinate retrieval, grounding, evidence acquisition, verification | [AnalysisPipeline](../../services/api/src/antagonist_api/orchestration/analysis_pipeline.py) |
| Metadata RAG | Return distinct candidate series, their matching chunk and retrieval provenance | [RAG routes](../../services/rag_api/api.py), [Chroma store](../../services/rag_api/chroma_store.py) |
| Retrieval adapter | Check that returned metadata and versions match the API's catalog | [SeriesRetriever](../../services/api/src/antagonist_api/retrieval.py) |
| Grounder | Produce a structured `ClaimSpec`, or identify unresolved fields | [ClaimGrounder](../../ml/src/antagonist_ml/inference/grounding.py) |
| Observation client | Request the exact FRED dates/windows and validate the response | [ObservationClient](../../services/api/src/antagonist_api/observations.py) |
| Deterministic verifier | Validate evidence, calculate exactly, and return a verdict or reasoned abstention | [QuantitativeVerifier](../../services/api/src/antagonist_api/verification/quantitative_verifier.py) |
| Series reranker | Score up to five query/document pairs and reorder candidates under explicit rules | [Reranker](../../services/rag_api/reranker.py) |
| Shared contracts | Define the typed data exchanged by the API and frontend | [Python contracts](../../packages/contracts/src/antagonist_contracts/models.py), [generated transport types](../../apps/web/api/generated/analysis_response.ts) and [runtime validation](../../apps/web/api/contracts.ts) |

### Canonical frontend boundaries

The full review workspace now lives in `apps/web`, built with React, TypeScript,
Vinext/Vite and Tailwind. Its production export is static; Node is a build tool,
and unprivileged Nginx serves the shipped files.

- `features/` owns input, claim review, evidence and Perspectives screens.
- `state/workflow.ts` owns typed modes, stages and coupled reset/result transitions;
  `state/use-live-workspace.ts` owns the live request lifecycle and rechecking.
- `api/client.ts` handles HTTP, cancellation and deadlines (30 seconds for readiness,
  90 seconds for analysis, including response bodies).
- `api/generated/` comes from backend JSON schemas. `api/contracts.ts` additionally
  validates received fields and evidence references at runtime.
- `features/review/model.ts` maps authoritative results into the UI without
  recalculating their truth. `demo/` retains the separate scripted experience.
- `WorkspaceBoundary.tsx` provides recovery from rendering errors; reloading
  clears this in-memory workspace. There is no saved-analysis store.

Only **Single claim** sends text to the API. **Discussion · Demo** and
**Screenshot · Demo** keep their fixtures and optional WebMCP tools. Live failures
remain errors. Claim review, evidence map, editing/rechecking, inclusion, original
input, provenance and Perspectives navigation work with live results; generated
arguments and synthesis remain unavailable there. The backend examples catalog
also remains unconnected. See the [frontend capability table](../../apps/web/README.md).

## 3. What data is stored, and where?

**We store metadata, search vectors, training examples and model artifacts. We fetch operational time-series values when a claim needs them.** We do not maintain a database containing all 1,000 observation histories.

| Data | Location | In Git? | Purpose |
|---|---|---|---|
| Metadata for 1,000 popular FRED series | [configs/fred_catalog.json](../../configs/fred_catalog.json) | Yes | Fixed catalog shared by retrieval and interpretation |
| Reviewed aliases, units and semantic rules | [configs/catalog.yaml](../../configs/catalog.yaml) | Yes | Additional definitions for UNRATE, PAYEMS and CPIAUCSL |
| Metadata chunks and embeddings | Docker volume `the-antagonist_chroma`, mounted at `/app/services/rag_api/chroma` | No | Persistent retrieval index |
| Downloaded embedding-model files | Docker volume `the-antagonist_hf-cache`, mounted at `/root/.cache/huggingface` | No | Reuse the pinned encoder without downloading it each start |
| 3,000 executable claim templates | [ml/data/examples/fred_popular_1000.jsonl](../../ml/data/examples/fred_popular_1000.jsonl) | Yes | Three direction examples per series; no assumed truth verdict |
| Model research data and results | [Experiments](../../experiments/harel/semantic-grounding-2026-10/README.md) | Small inputs/reports only | MiniLM training and evaluation; retired classifiers remain in Git history |
| Cross-encoder checkpoint and manifest | `artifacts/series-reranker-v1/` | No | CPU candidate reranking inside RAG |
| Small saved evaluation/live-response reports | [MS2 evidence directory](../milestones/ms2/evidence/README.md) | Yes | Record what a particular test run observed |
| Values fetched during an analysis | API request memory, then the response displayed by the browser | No automatic application persistence | Evidence for this request |
| FRED API key and local settings | Repository-root `.env` | No | Server configuration |

For a direct local RAG launch, the default Chroma directory is `services/rag_api/chroma`. Docker uses the named volume instead of that host directory. These can therefore contain different indexes.

The current recorded index has **1,000 distinct series represented by 1,288 chunks**. A series with long notes can occupy multiple chunks. Search groups results by series so one series does not consume all five candidate positions. The previous collection was retained; 1,288 is the current collection's count, not the total across every retained collection.

Numerical values do exist in the saved training and evaluation files. Those are explicit experiment records, separate from both the metadata index and normal API traffic. There is no implemented application database for accounts, discussions or saved analysis history.

## 4. Metadata preparation and search

Metadata refresh and index construction are different operations:

1. **Explicit refresh:** [refresh_fred_catalog.py](../../scripts/refresh_fred_catalog.py) queries FRED for popular-series metadata and writes the catalog. This requires the FRED key and does not fetch observations.
2. **Index construction:** [ingest.py](../../services/rag_api/ingest.py) reads the committed catalog, cleans notes, splits them into chunks, embeds them and writes Chroma. It needs no FRED key. A first run may download the embedding model.
3. **Runtime search:** the already-built index supplies candidates for user claims.

The chunker targets 120 words of notes per chunk, keeps sentences intact and overlaps one sentence when it fits. A sentence longer than the target remains intact. Every chunk repeats the title, units, frequency and seasonal adjustment. Even a series with no notes gets a searchable header. See [chunking policy](../../configs/chunking_policy.yaml) and [chunker](../../services/rag_api/chunking.py).

Search has three paths:

| Input | Retrieval behavior |
|---|---|
| A known series ID at the beginning, optionally after “The” | Exact lookup of the series' first chunk |
| A reviewed alias at the beginning | Put that series first, then distinct semantic neighbors |
| Other text | Embed the query and search metadata by cosine distance |

The response includes a `chunk_id`, such as `UNRATE#0`. A distance measures similarity, not the probability that a claim is true. Exact-ID and alias matches explicitly identify their matching method. A retrieval match alone does not authorize a calculation: grounding must still interpret the complete sentence.

Ingestion reuses an index whose expected chunk IDs are complete. If a series is missing a chunk, ingestion rebuilds that series. Unexpected IDs cause an error. Catalog, encoder or chunk-policy changes select a new collection, preserving earlier collections. Stop the running RAG service before a separate ingestion process opens the same embedded store; follow the [RAG run instructions](../../services/rag_api/README.md).

## 5. The models have different jobs

| Model | Job | Runtime |
|---|---|---|
| Frozen `google/embeddinggemma-2` | Produce query/document vectors for Chroma retrieval | RAG and ingestion; pinned upstream revision |
| Fine-tuned MiniLM cross-encoder | Score original query/candidate documents and reorder the first five | RAG, CPU, loaded once from a validated local checkpoint |

MiniLM is the only project-trained runtime model. The logistic-regression series
selector and decision-tree verdict classifier are [retired](../research/retired-models.md).
The grounder still requires a complete supported sentence, exact ID or reviewed
alias, and a genuine retrieved candidate. First place is not permission to select
an unreviewed metric.

The [experiment](../../experiments/harel/semantic-grounding-2026-10/README.md)
contains training; the ML exporter packages weights, tokenizer/configuration,
file hashes and compatibility metadata. No production import depends on experiments.
The immutable checkpoint is unchanged. Runtime policy
`preserve-rules-dollar-basis-v2` separately preserves exact-ID/alias priority,
stable ties and the tail, and constrains explicit real/nominal dollar wording.
Candidate membership, documents and original cosine distances remain intact.

`active` returns reordered candidates and separate `reranking` provenance.
`shadow` logs proposed ordering without changing responses; `off` skips loading.
Missing/incompatible weights or inference errors preserve retrieval with explicit
status. Only one scoring call runs at a time; active calls wait at most two seconds
for that lock before returning `busy`. There is no hard inference execution timeout.
See [runtime setup](../../services/rag_api/README.md#candidate-reranker) and
[measured limits](../milestones/ms2/reranker-active.md).

## 6. Containers, connections and startup

The deployed topology is defined in [compose.yaml](../../compose.yaml).

| Compose service | Technology | Host address | Role |
|---|---|---|---|
| `web` | React/TypeScript, exported by Vinext/Vite; served by unprivileged Nginx | `http://127.0.0.1:5175` → container port 8080 | User interface and API proxy |
| `api` | Python 3.13, FastAPI | `http://127.0.0.1:8002` → container port 8000 | Analysis and numerical evidence |
| `rag_api` | Python 3.14, FastAPI, SentenceTransformers, Chroma | `http://127.0.0.1:8001` → container port 8001 | Metadata search and embeddings |
| `ingest` | Same image as `rag_api` | No HTTP port | Build/reuse the metadata index, then exit |
| `api-tests`, `rag-tests`, `ml-tests` | Dedicated image test targets | No HTTP port | Explicit jobs under the `test` profile |

Inside Docker, Nginx reaches `http://api:8000`; the analysis API reaches `http://rag_api:8001`. Host ports are bound to loopback. This is the implemented local deployment, not a public hosted service.

Startup order is **ingestion succeeds → RAG becomes healthy → API becomes healthy → web starts**. The named volumes preserve the index and encoder cache between ordinary stops. Only RAG mounts artifacts, read-only. The API has no trained artifact mount; the old training Compose jobs are removed.

### Configuration

| Setting | Used by | Meaning |
|---|---|---|
| `FRED_API_KEY` | Analysis API; explicit refresh tooling | Access to FRED; stays on the server |
| `RAG_API_URL` | Analysis API | RAG address, set by Compose |
| `RERANKER_MODE` | RAG | `active` (default), `shadow` comparison, or `off` rollback; never automatic grounding |
| `RERANKER_MODEL_PATH` | RAG | Exported checkpoint directory; defaults to `/app/artifacts/series-reranker-v1` |

Docker uses `/app/artifacts/series-reranker-v1`; direct host launches need a host
path. Missing weights leave index readiness intact and report
`/ready.reranker.available: false`. A fresh checkout therefore operates with
retrieval fallback until the checkpoint is reproduced/exported. Verify mode,
availability and policy version explicitly.

See the [root quickstart](../../README.md#run) and
[reranker setup](../../services/rag_api/README.md#candidate-reranker).

### Health is different from readiness

| Check | What it establishes |
|---|---|
| Web `/healthz` and `/` | Nginx health check and the static frontend; neither proves API readiness |
| Analysis `/api/v1/health` | The API process can answer a liveness request; this is its Docker health check |
| RAG `/ready` | The selected collection contains exactly the expected chunk IDs; also reports versions, counts and separate reranker availability |
| Analysis `/api/v1/ready` | A real example traverses retrieval, grounding, FRED and verification, with reranking or disclosed retrieval fallback |

The full analysis readiness probe makes live FRED requests. A healthy API container alone does not prove that live verification works. RAG readiness checks completeness of IDs, not a fresh numerical comparison of every stored vector.

## 7. Interfaces and response structure

| Caller → service | Endpoint | Result |
|---|---|---|
| Browser → analysis API, through Nginx | `POST /api/v1/analyze` | One claim's analysis |
| Developer → analysis API | `GET /api/v1/examples` | Catalog and generated examples; picker not yet connected to the canonical frontend |
| Browser/developer → analysis API | `GET /api/v1/ready`, `GET /api/v1/health` | Readiness and liveness |
| Analysis API → RAG | `POST /search` | Up to `top_k` distinct series; default 5 |
| Docker/developer → RAG | `GET /ready` | Index completeness, versions and separate reranker availability/counters |
| Analysis API → FRED | `GET /fred/series/observations` | Values within the two required date windows |

`/search` also accepts `semantic_only: true` for retrieval evaluation. The current application does not have a RAG `/data` route; the analysis API owns live observations.

The public analysis contract is **v0.7.0**. Decimal values travel as strings, preserving their source precision.

| Response part | What the reader can inspect |
|---|---|
| Analysis envelope | Analysis ID, submitted text, execution mode and schema/model/verifier/catalog versions |
| `claim_results[].claim` | Selected series, dates, operator, units, transformation and unresolved fields |
| `selected_series` and `grounding` | Retrieved chunk, matching method, metadata and interpretation implementation |
| `observations` | Dated values, source links, acquisition time and FRED realtime interval |
| `calculation` | Formula, calculated value, unit and evidence IDs |
| `verdict`, `eligibility`, `reasons`, `explanation` | Authoritative outcome or reason for abstaining |
| `selected_series.reranking` | Status, original/returned rank, relevance logit and model/policy versions |

The frontend renders these fields; it does not recalculate the verdict. Its main badge uses `verdict` and `eligibility`. Reranking diagnostics appear under **Definition & provenance**. `verdict_model` is removed; envelope `model_version` is an applied reranker version or null.

## 8. Compatibility and provenance

The pipeline checks that its parts agree before using their output:

| Boundary | Checks implemented |
|---|---|
| API → browser | Schema-derived transport types checked for drift; runtime response fields and evidence-reference validation |
| Catalog and reviewed definitions | Reviewed title, units, frequency and seasonal adjustment agree with pinned metadata |
| Index construction | Collection identity includes catalog, embedding and chunk-policy fingerprints |
| RAG → analysis API | Catalog fingerprint, embedding revision, document version, metadata fields and chunk-ID format |
| Checkpoint → RAG | Every file hash, catalog/encoder/document compatibility and inference settings; separate runtime policy version |
| FRED → observation client | Requested dates, raw units mode, response counts, duplicates, decimal values and realtime consistency |
| Evidence → verifier | Exact required observations, matching series/units/definition, value bounds and common acquisition/realtime provenance |

FRED's observation response supplies dates, values and realtime information. Series units, geography, frequency and adjustment are attached from the pinned catalog; they are not independently rediscovered from each numeric response. For most explicit-ID series, geography remains “as defined by the FRED series”; the three monthly pilot series have more specific definitions.

At this baseline, the metadata export is `fred-popular-1000-2026-10-15`, catalog policy is `fred-calculations-4`, numerical verifier policy remains `fred-calculations-3`, parser is `fred-calculation-rules-4`, and document policy is `sentence-notes120-overlap1-v2`. The encoder revision is pinned in the [store](../../services/rag_api/chroma_store.py).

Not every identifier appears in every response. In particular, the analysis envelope's `catalog_version` is the semantic policy version. Full catalog/index identity is available in RAG readiness and saved run evidence; the Git commit comes from the checkout. The response is not a self-contained archive of code, models and observations.

The observation client pins the second request to the first response's realtime interval. This keeps the pair consistent within a run. It does not reconstruct historical first-release data: a later live analysis can see revised values.

## 9. Implemented scope and current limits

| Capability | Current boundary |
|---|---|
| Higher/lower/unchanged comparison | Explicit IDs across all 1,000 catalog series, with valid exact observation dates |
| Natural-language subjects | Reviewed aliases for UNRATE, PAYEMS, CPIAUCSL and DGS30 only |
| Absolute amount of change | Reviewed unit mappings for UNRATE, PAYEMS and CPIAUCSL |
| Relative percentage change | Supported grammar and catalog series; requires a positive starting value |
| Year-over-year comparison | Monthly series, comparing the same month one year apart |
| Calendar-year mean | Only the three reviewed monthly series; all 12 months in each year required |
| Missing date/value | Abstain; no nearest-date substitution or partial-year average |
| Service or provider outage | HTTP failure; no truth verdict and no automatic fixture fallback |

The supported examples are described in the [flow document](claim-verification-flow.md#5-calculation-rules-with-examples). Indexing 1,000 series does not mean unrestricted wording or every statistical operation is supported.

Not implemented in this request path: arbitrary web-source fact checking, causal or forecast verification, historical first-release claims, cross-series arithmetic, ambiguous weekly aggregation, discussion claim extraction, automated screenshot/OCR analysis, multi-agent debate, accounts or a discussion backend. The browser retains discussion and image-preview/manual-transcription demos, plus the live evidence map and Perspectives shell; their presence does not imply backend extraction or generated cases.

## 10. Tests, evidence and team responsibilities

The architecture has checks at each boundary: parser/unit tests, exact-calculation tests, observation and retrieval adapters, contract tests, pipeline integration, real temporary Chroma tests, checkpoint/export parity tests, frontend tests/builds, and opt-in live HTTP checks. See the [test map](../../tests/README.md) and [CI workflow](../../.github/workflows/test.yml).

CI has four jobs: `offline`, `frontend-browser`, `frontend-integration` and
`frontend-security`. The frontend checks contracts, formatting, lint, types,
unit/render behavior, production export, desktop/mobile Chromium workflows and
visual references. An isolated Nginx-to-FastAPI smoke test substitutes only
external retrieval/observation sources. Dependency and shipped-image gates have
an explicitly documented temporary build-only advisory exception; see the
[October 17 release record](../milestones/ms2/frontend-integration-2026-10-17.md).

The [recorded chunked-integration run](../milestones/ms2/evidence/chunked-retrieval-live.json) documents 1,000 exact-ID retrieval checks, 1,288 current chunks, live claim/calculation checks and the four shadow labels. Offline CI does not establish live FRED availability or natural-language accuracy.

For understanding the work split: **Martin's workstream** supplies metadata acquisition, cleaning, embeddings and retrieval; **Harel's integration work** connects interpretation, observations, deterministic calculations, learned-model experiments and the evidence UI; **Pam's runtime workstream** covers reproducible operation and deployment acceptance. This describes the component boundaries, not completion or approval of each person's remaining tasks.

Independent human-reviewed claim evaluation, a controlled retrieval-quality comparison, another-machine setup rehearsal and broader team/milestone acceptance remain separate work. The two guides here document what exists so those next steps can be assessed against a common architecture.
