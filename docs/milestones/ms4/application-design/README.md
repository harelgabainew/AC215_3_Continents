# MS4 application design

**December 3 current implementation:** [the synchronization review](../documents/MAIN_SYNC_REVIEW_2026-12-03.md)
describes the new chat-like paste input, progress checkpoints, argument decomposition,
ERE detail panels and Perspectives flow. The screenshots below remain December 1
receipts in the earlier layout. Cloud RAG configuration is active; the full local
MS4 profile remains shadow. Both preserve protected identifiers and deterministic
verification. This pass does not supply new hosted execution evidence.

**Current submission guide, December 1, 2026.** Implemented behavior is based on
released main `6313b66bca879524395afeadd2a76761b3c3e2d8`, plus this submission's
local startup packaging. The [release record](../documents/RELEASE_RECORD.md)
identifies deployed images, checks and limits. The [presentation](../presentation/README.md)
follows Harel's supplied MS3 deck, with editable diagrams and source-specific notes.
The [November 26 design and green v3 deck record](design-record-2026-11-26-and-v3.md)
is preserved as history; it is not the current submission deck.

## 1. User interface and primary flows

The original submitted MS1 mockup has not been identified. The sibling `project`
folder has two proposal DOCX files without embedded images; which was submitted
is unconfirmed. These genuine [MS2 implementation captures](../../ms2/evidence/harel-2026-10-19/README.md)
provide the earlier design baseline. They are not invented historical wireframes.

| MS2 input | MS2 result | MS2 evidence map |
|---|---|---|
| ![MS2 input](../../ms2/evidence/harel-2026-10-19/frontend-input.png) | ![MS2 result](../../ms2/evidence/harel-2026-10-19/frontend-result.png) | ![MS2 map](../../ms2/evidence/harel-2026-10-19/frontend-evidence-map.png) |

**Current Claim:** enter/load an argument ? live progress in Claims & evidence ?
at-a-glance coverage and independent numerical checks ? optional one-round recovery
of unresolved interpretations ? short cited assessment. Completed facts stay visible;
users can continue with available evidence. The Evidence map is no longer a required
Claim navigation step.

**Current Discussion:** paste a thread/load an example ? parse source contributions
and analyze directly ? per-source progress, statements and facts ? optional one-round
recovery ? arbiter first, then supporting and opposing cases. Original comments and
details remain expandable. With no main post, a generated topic is an explicit
comparison focus, never an attributed participant statement or missing factual
context. Stance, opinion and inflammatory tone are separate dimensions.

![Current Claim numerical evidence](screens/claim-facts.png)

![Current Discussion arbiter](screens/arbiter-panel.png)

These are saved December 1 **real hosted API receipts** replayed in the current
local frontend without account details. They are not new model calls or mockups.
Original execution, desktop/mobile checks and receipt hashes are in the
[release evidence](../evidence/release-2026-12-01/README.md). The full
[Claim screen](screens/claim-panel.png) includes factual gates and ERE. Discussion
classification remained partial even though its five numerical checks and three
reports completed; this limitation remains explicit.

## 2. Solution architecture

```mermaid
flowchart LR
  Browser --> API[FastAPI / identity / durable resources]
  API --> Store[(SQLite locally / Firestore in cloud)]
  Store --> Workers[Claim and Discussion workers]
  Workers --> Jev[Jev extraction and interpretation]
  Workers --> RAG[Metadata retrieval + guarded reranker]
  RAG --> Chroma[(Chroma)]
  Workers --> FRED[FRED observations]
  Workers --> Facts[Deterministic facts and gates]
  Facts --> ERE[Eligible historical model context]
  Facts --> Reports[Claim assessment OR cases + arbiter]
  ERE --> Reports
  Reports --> Store
  API --> Browser
```

RAG ranks metadata candidates, not truth. Deterministic code owns numerical
verdicts. ERE adds conditional in-sample context after eligible passed gates.
Agents explain evidence and its limits; they cannot rewrite numerical receipts.

## 3. Technical architecture and patterns

| Component | Technology and responsibility |
|---|---|
| Frontend | React, TypeScript, Vinext/Vite; feature modules and runtime response guards; Nginx container |
| API | FastAPI/Pydantic; separate Claim/Discussion resources; owner checks, revisions, cancellation and idempotency |
| Durable execution | SQLite/polling locally; Firestore/authenticated worker delivery in cloud; leases and stage checkpoints |
| Grounding | Jev, metadata candidates and typed supported operations with exact calendar/observation requirements |
| Factual verification | FRED/ALFRED transport, units and numerical operators; independent receipts and factual gates |
| Retrieval | Chroma; trained MiniLM cross-encoder with original-document compatibility; cloud config active, full local MS4 profile shadow |
| ERE | Separate FastAPI service; monthly transforms, lag selection and multivariate fitting; versioned readers |
| Reports | Vertex; schema, citation, source-coverage and narrow prose guards; counts computed from evidence |
| Cloud | Firebase Hosting/Auth, Cloud Run, Firestore, private Chroma VM and component Pulumi stacks |

Recovery invalidates changed dependencies and retains genuinely unchanged checks.
Missing context, unsupported calculations and service failures are distinct outcomes.
Daily/per-job usage bounds remain on by default. Production never imports experiments
or golden answer specifications.

## 4. End-to-end data flow

```mermaid
flowchart TD
  Catalog[Versioned FRED catalog] --> Chunk[Metadata preprocessing / chunking]
  Chunk --> Embed[Sentence-transformer embeddings]
  Embed --> Index[(Chroma)]
  Input[Original argument / source comments] --> Extract[Jev statements, context and links]
  Extract --> Candidates[RAG candidates / guarded cross-encoder]
  Index --> Candidates
  Candidates --> Spec[Typed metric + operation + dates + requirements]
  Spec --> Obs[FRED observations and vintage]
  Obs --> Facts[Deterministic receipts and independent results]
  Facts --> Gate[Factual prerequisite gate]
  Gate --> Fit[Eligible historical ERE fit]
  Facts --> Coverage[Computed source coverage]
  Fit --> Context[Evidence and explicit model limits]
  Coverage --> Context
  Context --> Agents[Claim assessment OR two cases then arbiter]
  Facts --> Saved[(Durable result)]
  Agents --> Saved
  Saved --> Poll[API status/result polling]
  Poll --> UI[Evidence and explanation]
```

The catalog contains 1,000 reviewed series. Operation support does not mean every
wording is supported. ?Highest since? needs observations over the full interval;
prompting cannot substitute for its numerical operation. Source comments retain
identity, counts retain denominators, and ranking scores are not truth probabilities.

## 5. Runtime sequence

```mermaid
sequenceDiagram
  actor Person
  participant UI as Browser
  participant API
  participant Store
  participant Worker
  participant Providers as Jev / RAG / FRED
  participant ERE
  Person->>UI: Paste argument and analyze claim
  UI->>API: POST preparations (evidence_first)
  API->>Store: Save owner-scoped session
  API-->>UI: Session ID and queued status
  Worker->>Store: Claim revision and lease
  Worker->>Providers: Extract, ground, acquire observations
  Worker->>Worker: Verify facts and retain receipts and gates
  opt Passed gate and eligible series
    Worker->>ERE: Versioned historical fit
    ERE-->>Worker: Model context or explicit unavailability
  end
  Worker->>Store: Save evidence, including unresolved parts
  loop Until terminal state
    UI->>API: GET session
    API-->>UI: Progress and available evidence
  end
  opt User elects one recovery round
    UI->>API: POST recover (expected revision and context)
    Worker->>Worker: Recompute affected checks and retain unchanged receipts
  end
  Person->>UI: View assessment
  UI->>API: POST assessment
  Worker->>Worker: Generate/validate cited report
  Worker->>Store: Save report with facts unchanged
  API-->>UI: Polled saved result
```

Discussion uses its own job and source classification, the same argument executor
per eligible comment, then two cases and an arbiter. A later timeout preserves
completed facts. Cancelled work or a lost lease cannot commit new results. See the
[detailed Discussion sequence](../../../architecture/discussion-verification-flow.md).

## 6. API contract summary

| Method and path | Request / response shape |
|---|---|
| GET `/api/v1/preparations/capabilities` | Enabled preparation, recovery and assessment features |
| POST `/api/v1/preparations` | Source, context, date/time zone, evidence-first flag ? session ID, revision, lifecycle state and evidence |
| GET `/api/v1/preparations/{sid}` | Owner-scoped progress, preparation, analysis and optional assessment |
| POST `/api/v1/preparations/{sid}/answers` or `/recover` | Expected revision and context ? revised session; recovery bounded |
| POST `/api/v1/preparations/{sid}/assessment` | Expected revision ? pending/completed cited Claim report |
| POST `/api/v1/preparations/{sid}/execute`, `/retry`, `/cancel` | Explicit lifecycle action; legacy preparation sequence remains readable |
| GET `/api/v1/discussions/capabilities` | Admission, preparation and synthesis capabilities |
| POST `/api/v1/discussions` | Main post/focus, source comments, time context, idempotency key ? durable job/status URL |
| GET `/api/v1/discussions/{job_id}` | Stages, per-source analyses, coverage, reports and partial/failure states |
| POST `/api/v1/discussions/{job_id}/preparation` or `/cancel` | Revision-checked source clarification/continuation or cancellation |
| POST `/api/v1/analyze` | Retained synchronous argument route for legacy/disabled-preparation clients |
| GET `/api/v1/health`, `/ready`, `/examples` | Liveness, real-provider readiness and demonstration inputs |

[Contracts](../../../../packages/contracts/README.md) are the executable schema
source. [API documentation](../../../../services/api/README.md) and local
http://127.0.0.1:8002/docs define all fields. Lifecycle state, numerical verdict
and model-context status are separate. Cloud requests require the allowlisted
signed-in owner; local loopback uses the explicit development identity.

## 7. Code organization, startup and tests

| Directory | Responsibility |
|---|---|
| `apps/web` | Input/evidence/recovery/report UI; generated API consumers |
| `services/api` | Routes, durable stores/workers, orchestration, grounding, verification and report prompts/guards |
| `services/rag_api` | Metadata ingestion/retrieval, trained reranker compatibility/logging |
| `services/ere` | Versioned ERE serving and cloud pipeline integration |
| `ml/src/antagonist_ml/ere` | Statistical fitting, transforms and selection |
| `packages/contracts` | Shared source schemas and export rules |
| Component `pulumi` directories | Infrastructure programs and tests |
| `tests`, frontend tests, `scripts` | Offline lanes, browser/HTTP checks and opt-in live tools |
| `experiments`, `golden_dataset` | Isolated investigation/evaluation; never runtime imports |

The [root quickstart](../../../../README.md#setup-and-installation) and
[startup runbook](../../../../infra/runbooks/startup.md) explain `just ms4-up` after
one-time credential/model setup. Web uses 5175, API 8002 and RAG 8001; other services
stay internal. The [test guide](../../../../tests/README.md) covers unit, integration,
system, infrastructure and coverage commands. The reviewed main passed all 19 Tests
jobs with 93.02% backend line coverage; see [release evidence](../evidence/release-2026-12-01/README.md).
This exceeds the [MS4 requirement](https://harvard-iacs.github.io/2026-AC215/milestone4/)
but does not measure model accuracy. New packaging has its own verification record.
Independent semantic acceptance, ERE forecasting and broader latency/load testing
remain open.
