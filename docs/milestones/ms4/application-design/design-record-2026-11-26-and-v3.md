# MS4 application design

**December 1 release deck:** [ms4-application-design-v3.pptx](ms4-application-design-v3.pptx)
contains 14 editable slides with source notes, covering Phases 1–7, the approved
evidence-first UI, grounding/recovery, agents, ERE, reranking, durability, tests
and release safeguards. It uses the previous deck's green palette and
Cambria/Calibri fonts. All slides were rendered in PowerPoint and checked for
text overflow. The screen structures are editable diagrams, not claimed screenshots.
Deployment status and known live-provider limitations are in the
[release record](../documents/RELEASE_RECORD.md).

The earlier decks and the November 26 architecture record below are preserved as
history. Rebuild v3 from the repository root with `source/build-v3.ps1` in this
directory (Windows and installed PowerPoint required); edit `source/v3-slides.json`
for content and speaker notes. No provider calls or credentials are involved.

**Historical status:** implementation checked November 26, 2026 against `main` at
`6cbe4cf`, contract 0.10.0. MS4 record for deliverable 1. The authorities are the
[current architecture](../../../architecture/current-technical-architecture.md), the
[argument flow](../../../architecture/argument-verification-flow.md), the
[Discussion Live flow](../../../architecture/discussion-verification-flow.md), the
[contract guide](../../../../packages/contracts/README.md) and the
[API guide](../../../../services/api/README.md); where this page differs, they are right.

**Slides:** [ms4-application-design-v2.pptx](ms4-application-design-v2.pptx), nine slides:
a cover, one slide per section below and a second Technical Architecture slide (the
deployment view).
Every slide includes speaker notes. The [original deck](ms4-application-design.pptx)
is preserved.

## 1. User Interface Mockups / Wireframes

**Provenance.** The MS1 mockup is not in this repository. The
[MS1 record](../../ms1/README.md) names two proposal drafts kept outside it and does
not confirm which was submitted. The screens below are captures of the running
frontend, not wireframes.

Primary flow, MS2 ([October 19, 2026 capture](../../ms2/evidence/harel-2026-10-19/README.md), live mode):

| 1. Enter one claim | 2. Review the verdict | 3. Inspect the evidence map |
|---|---|---|
| ![MS2 input screen](../../ms2/evidence/harel-2026-10-19/frontend-input.png) | ![MS2 claim review](../../ms2/evidence/harel-2026-10-19/frontend-result.png) | ![MS2 evidence map](../../ms2/evidence/harel-2026-10-19/frontend-evidence-map.png) |
| `Discussion` tab, `Single claim` mode, text up to 8,000 characters, optional reference date | `Claims & evidence` tab: verdict, FRED observations, calculation | Source comment → canonical claim → evidence and calculation |

Current screens (top of each full-page capture):

| Argument review, November 4 | Discussion Live, November 21 |
|---|---|
| ![Argument review](screens/argument-review-2026-11-04.png) | ![Discussion Live cases](screens/discussion-live-2026-11-21.png) |
| One argument, up to six statements, a verdict and `View evidence` per statement. [Source](../../ms3/evidence/argument-integration-review-2026-11-04/live-argument.png) | Supporting and opposing cases over one shared evidence record, with stage progress. [Source](../evidence/discussion-live-integration-2026-11-21/release-followup/ui-shots/perspectives-desktop.png) |

```mermaid
flowchart LR
    A[Sign in with Google<br/>cloud only] --> B[Discussion tab:<br/>enter argument]
    B --> C{Analyze}
    C -->|running| D[Loading state]
    D --> E[Claims & evidence:<br/>verdict per statement]
    D -->|422, 503, timeout| X[Error alert,<br/>input kept]
    E --> F[View evidence:<br/>observations, calculation,<br/>provenance]
    E --> G[Evidence map]
    E --> H[Statistical context:<br/>optional ERE report]
    E -->|Edit argument| B
    E -->|no checkable statement| Y[Clarification or<br/>abstention shown]
```

Modes on the input screen: `Single claim` (live), `Discussion · Live` (job with
polling and cancel), `Discussion · Demo` and `Screenshot · Demo` (demonstrations).
Desktop is the reference layout; browser tests also run a mobile viewport.

## 2. Solution Architecture

```mermaid
flowchart LR
    U([User browser]) --> W[Web app<br/>Nginx locally, Firebase Hosting in cloud]
    W -->|HTTPS, JSON| A[Analysis API]
    A --> J[Jev 1.14.0<br/>hosted extraction model]
    A --> R[RAG API]
    R --> C[(Chroma<br/>metadata index)]
    A --> F[FRED API<br/>observations]
    A -.optional.-> E[ERE report service]
    A --> D[Discussion job API and worker]
    D --> S[(SQLite locally,<br/>Firestore configured)]
    D -.optional.-> V[Vertex AI<br/>report roles]
    I[Ingestion job] --> C
    P[Vertex AI pipeline<br/>snapshot, select, validate] --> B[(Report bundle)] --> E
    T[Reranker training<br/>Vertex AI, W&B] --> M[(Reranker weights)] --> R
```

| Component | Responsibility |
|---|---|
| Web app | Argument input, statement review, evidence, statistical context; Google sign-in in cloud |
| Analysis API | Orchestrates extraction, retrieval, typed compilation, FRED fetches, deterministic verdicts, factual gates |
| Jev | Structured extraction only; never a source of numbers or verdicts |
| RAG API + Chroma | Ranks FRED series metadata; ranking is not truth |
| FRED | Exact observations on demand, with dates and vintage |
| ERE service | Optional frozen in-sample predictor-selection report after a passed gate |
| Discussion job API/worker | Durable, owner-scoped jobs over several sources; reuses the argument executor |
| Offline jobs | Index ingestion, reranker training, ERE pipeline; none runs during a request |

Cloud Run hosts the API, RAG and ERE; Chroma runs on a Compute Engine VM; the web
app is on Firebase Hosting. The Discussion cloud path (Firestore, Cloud Tasks,
private worker) is defined in Pulumi and not deployed.

## 3. Technical Architecture

Deployment view (cloud; local Compose runs the same services behind Nginx):

![Deployment view: a React single-page app on Firebase Hosting calls the Analysis API on Cloud Run; the API calls the ERE service and the RAG API on Cloud Run, Jev, the FRED API and Vertex AI; the RAG API reads Chroma on a Compute Engine VM](diagrams/technical-architecture-deployment.png)

| Hop | Path | Protocol and authentication |
|---|---|---|
| 1 | Browser → Analysis API | HTTPS JSON; Firebase ID token from an allowlisted account |
| 2 | Analysis API → RAG API, ERE service | HTTPS; Cloud Run ID token (`RAG_AUTH`, `ERE_AUTH` = `google-id-token`); the API runtime account holds `roles/run.invoker` on both |
| 3 | RAG API → Chroma VM | HTTP on the private subnet; Direct VPC egress with the client network tag; the VM has no external IP |
| 4 | Analysis API → Jev, FRED, Vertex AI | HTTPS; Jev and FRED keys from Secret Manager; Vertex AI through the runtime service account |

| Layer | Technology |
|---|---|
| Frontend | React 19.2, TypeScript 5.9, Vinext 1.0 beta on Vite 8 (static export), Tailwind CSS 4, Base UI, Firebase Auth 12 |
| Web serving | Unprivileged Nginx (static files and `/api/` proxy) locally; Firebase Hosting in cloud |
| API | Python 3.13, FastAPI 0.142, Uvicorn, Pydantic 2.11, httpx, PyJWT and google-auth |
| Retrieval | Python 3.14, FastAPI, ChromaDB 1.5.9, sentence-transformers 6.1, PyTorch 2.13 |
| Models | `google/embeddinggemma-2` embeddings (pinned revision); project-trained MiniLM cross-encoder reranker; Jev 1.14.0; Vertex AI report roles |
| Statistics | statsmodels 0.15, pandas 3.1, NumPy 2.5 (offline ERE selection) |
| Data | Pinned catalog of 1,000 FRED series; FRED API; DVC pointers; `data/manifest.json` hashes |
| Packaging | Docker multi-stage images, Docker Compose, uv and npm lockfiles |
| Infrastructure | Pulumi (JavaScript), Cloud Run, Compute Engine, Firebase Hosting, Artifact Registry, Cloud Scheduler, Vertex AI Pipelines |
| CI/CD | GitHub Actions; see [CI and testing](../ci-and-testing/README.md) |

**Linting.** Ruff checks Python; oxlint checks frontend JavaScript/TypeScript.
oxfmt formats the frontend, and TypeScript checks types.

| Design pattern | Where |
|---|---|
| Contract-first: one Pydantic source → JSON Schema → generated TypeScript types and runtime guards | `packages/contracts`, `apps/web/api/generated` |
| The model extracts, deterministic code decides: typed compiler, then numerical verifier | `ml/src/antagonist_ml/inference`, `services/api/.../verification` |
| Retrieve then rerank; candidates validated before use | `services/rag_api`, `services/api/.../retrieval.py` |
| Fail closed: abstain or 503, never a guessed verdict; optional stages cannot change factual results | `orchestration/argument_pipeline.py`, `ere_adapter.py` |
| Asynchronous durable jobs: idempotency key, staged checkpoints, polling, cancellation | `services/api/.../jobs`, `routes/discussions.py` |
| Stateless services configured by environment; secrets backend-only | Compose, Pulumi stacks |
| Feature-sliced frontend: `features/`, `state/`, `api/` | `apps/web` |

## 4. Data Flow Diagram

```mermaid
flowchart LR
    subgraph Ingestion
      A1[FRED metadata<br/>configs/fred_catalog.json<br/>1,000 series]
    end
    subgraph Preprocessing
      B1[Clean notes<br/>cleaning.py] --> B2[Sentence chunks<br/>chunking.py, policy v3]
    end
    subgraph Index
      C1[Embed<br/>embeddinggemma-2] --> C2[(Chroma collection)]
    end
    subgraph Inference
      D1[Jev: statements,<br/>spans, links] --> D2[RAG search<br/>+ MiniLM rerank]
      D2 --> D3[Jev selection +<br/>typed compiler → ClaimSpec]
      D3 --> D4[FRED observations]
      D4 --> D5[Deterministic verifier<br/>+ factual gate]
    end
    subgraph API
      E1[AnalysisResponse<br/>contract 0.10.0]
    end
    subgraph Frontend
      F1[Guards validate;<br/>verdict, evidence,<br/>provenance]
    end
    A1 --> B1
    B2 --> C1
    C2 --> D2
    U([User text]) --> D1
    D5 --> E1 --> F1
```

- Chroma stores series descriptions, metadata and embeddings. It stores no numerical histories.
- Observations come from FRED per request, with one shared vintage per analysis.
- A single-claim analysis is not persisted. Discussion jobs persist input, stages and results per owner.
- Logs carry request IDs, stage timings and hashes, not raw input or keys.

## 5. Sequence Diagram

Primary flow: one person's argument through `POST /api/v1/analyze`.

```mermaid
sequenceDiagram
    actor User
    participant Web as Web UI
    participant API as Analysis API
    participant Jev
    participant RAG as RAG API + Chroma
    participant FRED
    participant ERE as ERE (optional)
    User->>Web: Enter argument, Analyze
    Web->>API: POST /api/v1/analyze (Bearer ID token in cloud)
    API->>API: Verify token, capture reference date and time zone
    API->>Jev: Extract statements, spans, asserted links
    Jev-->>API: 0 to 6 statements
    loop Each eligible statement
        API->>RAG: POST /search {query, top_k}
        RAG-->>API: Ranked series candidates
        API->>Jev: Source and calculation questions
        Jev-->>API: Selections
        API->>API: Typed compiler → ClaimSpec
        API->>FRED: Fetch required observations
        FRED-->>API: Values, dates, vintage
        API->>API: Deterministic verdict
    end
    API->>API: Factual gate per relationship
    opt Gate passed and metrics eligible
        API->>ERE: POST /api/v1/relationships/analyze
        ERE-->>API: Frozen selection report or status
    end
    API-->>Web: 200 AnalysisResponse
    Web->>Web: Runtime guards, render
    Web-->>User: Verdicts, evidence, context
```

Limits: 310 s API deadline, 330 s browser and proxy; at most 64 Jev calls and 256
FRED requests per analysis; 10 s shared ERE budget. The Discussion Live sequence is
in the [Discussion Live flow](../../../architecture/discussion-verification-flow.md#contracts-and-bounds).

## 6. API Contract Summary

Public API, base path `/api/v1`. With `AUTH_MODE=firebase` every route except
`/health` needs a Firebase ID token from an allowlisted account.

| Method | Path | Request | Response |
|---|---|---|---|
| GET | `/health` | none | 200 liveness; no external calls |
| GET | `/ready` | none | 200, or 503 until a live Jev/RAG/FRED example works |
| GET | `/examples` | none | 1,000 catalog series and template examples, no values |
| POST | `/analyze` | `AnalyzeRequest`: `text` (1 to 8,000 chars), `input_type` (`single_claim`), `reference_date?` (`YYYY-MM-DD`), `time_zone` (IANA, default `UTC`) | 200 `AnalysisResponse`: `analysis_id`, `claim_results[]`, `argument`, `executions[]`, `relationships[]`, `warnings[]`, `time_context` |
| GET | `/discussions/capabilities` | none | `DiscussionCapabilities`: enabled features and limits |
| POST | `/discussions` | Header `Idempotency-Key`; `DiscussionRequest`: `main_post`, `comments[]` (max 4), `reference_date?`, `time_zone` | 202 `DiscussionJob` |
| GET | `/discussions/{job_id}` | none | `DiscussionJob`: `status`, `stages[]`, `result?` |
| POST | `/discussions/{job_id}/cancel` | none | `DiscussionJob` |

`ClaimResult.verdict`: `SUPPORTED`, `REFUTED`, `INSUFFICIENT_EVIDENCE` or null.
Job `status`: `queued`, `running`, `completed`, `partial`, `failed`,
`cancel_requested`, `cancelled`, `expired`.
Errors: 422 invalid input; 501 `input_type: discussion` on `/analyze`; 503 extraction
or total dependency failure. A per-claim failure stays inside a 200 response.

Internal services, not reachable from the browser:

| Service | Method | Path | Request → response |
|---|---|---|---|
| RAG | POST | `/search` | `query`, `top_k` (1 to 20), `semantic_only` → candidates with index identity |
| RAG | GET | `/ready` | index and model readiness |
| ERE | POST | `/api/v1/relationships/analyze` | `ERERequest` → `EREResponse` (`completed`, `unsupported`, `unavailable`, `error`) |
| ERE | GET | `/api/v1/health`, `/ready`, `/capabilities` | service state and supported profile |

Schemas: [packages/contracts/schemas](../../../../packages/contracts/schemas/README.md).
OpenAPI: `/docs` and `/openapi.json` on each FastAPI service
(local API: http://127.0.0.1:8002/docs). Recorded response:
[analyze-response.json](../../ms3/evidence/cloud-deploy-2026-11-11/analyze-response.json).

## 7. Code Organization

| Area | Location | Boundary |
|---|---|---|
| Frontend | `apps/web/` | Reaches the backend only over HTTP through `apps/web/api/`, with types generated from the shared schemas |
| Backend | `services/api/`, `services/rag_api/`, `services/ere/` | One Dockerfile, lockfile and Pulumi stack each; services call each other over HTTP, no cross-service imports |
| Data science | `ml/`, `experiments/`, `golden_dataset/`, `data/` | Production code has no import from `experiments/` or `golden_dataset/` |
| Shared contracts | `packages/contracts/` | Single source of request and response definitions |
| Infrastructure | `infra/`, `services/*/pulumi`, `apps/pulumi`, `.github/workflows/` | Deploy code beside the component it deploys |
| Tests | `tests/` (backend), `apps/web/tests/` (frontend) | Lanes defined once in `scripts/test_lanes.py` |

```text
apps/web/            features/  state/  api/  components/  tests/
services/api/        src/antagonist_api/{routes,orchestration,extraction,verification,jobs,discussion}
services/rag_api/    api.py  ingest.py  cleaning.py  chunking.py  chroma_store.py  reranker.py
services/ere/        src/antagonist_ere/  vertexpipeline/
packages/contracts/  src/antagonist_contracts/  schemas/
ml/                  src/antagonist_ml/{inference,training,ere}
experiments/         dated investigations and reranker training projects
```

- `ml/` is a shared library: the API and ERE import its inference code at runtime;
  its training and ERE selection code runs offline.
- CI audits each runtime image and fails if tests, fixtures, `experiments/` or
  `golden_dataset/` are inside it.
- `services/agents/` is placeholder code outside the live path.
