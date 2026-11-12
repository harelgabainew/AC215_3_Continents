# The Antagonist — Project and Implementation Guide

**November 12 reconciliation:** the [cloud record](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
now establishes November 11 deployment/access, a live factual API check, correlated
logs and a successful Vertex ERE bundle pipeline. The separate
[Vertex/W&B experiment](../experiments/pam/reranker-vertex-ai/README.md) records six
completed CPU/T4 training runs. Cloud MiniLM remains off; held-out ERE evaluation,
model promotion and complete operational acceptance remain open. Earlier dated
handoffs retain their original scope.

**November 6 update:** the Single claim mode now accepts one person's argument
with multiple subclaims. The forum remains separate. Parent text, individual
results/evidence and relationship factual gates are implemented. Compatible
passed gates can now display optional frozen ERE statistical context, with
causal assessment still unestablished.
The [current argument flow](architecture/argument-verification-flow.md) documents the implemented runtime and its validation.


**Maintained view: November 12, 2026.** This guide separates current code, dated
MS2 evidence and the new MS3 proposal. The [complete previous guide](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/PROJECT_GUIDE.md)
preserves the October 4 baseline, original model mathematics, work windows,
ownership proposals, update notes and submission/presentation material.
This revision does not create new implementation or teammate approval.

**Read with:** [README](../README.md), [SRS](SRS.md), [tracker](PROJECT_TRACKER.md),
[current architecture](architecture/README.md), [MS3 draft](milestones/ms3/PLAN_ms3_v2.md).

## Contents

1. [The project in plain language](#idea)
2. [Philosophy and boundaries](#philosophy)
3. [The full user journey](#journey)
4. [Architecture: implemented and proposed](#architecture)
5. [The actual trained model](#trained-model)
6. [Data and RAG](#data)
7. [Agents and explanation](#agents)
8. [Repository layout and documentation](#layout)
9. [Ownership and handoffs](#team)
10. [MS2 history and the MS3 execution plan](#ms2-plan)
11. [Startup, environments and configuration](#runtime)
12. [Testing and delivery evidence](#delivery)
13. [Future scope](#future)
14. [Decisions, risks and sources](#references)

<a id="idea"></a>
## 1. The project in plain language

An economic argument can contain true numerical statements and an unsupported
explanation connecting them. Antagonist should expose what is asserted, which
observations test it, what the calculations establish and what remains uncertain.
It evaluates propositions, not a person's intelligence or political preferences.

The current product extracts up to six statements from one person’s argument
and checks eligible historical claims independently against FRED. Jev supplies
source-linked structure and meaning; typed constraints keep ambiguous or
unsupported interpretations unresolved. The catalog contains 1,000 descriptions.
The browser shows the parent argument, individual evidence and factual relationship
gates and a separate statistical-context panel for the supported ERE profile.
Discussion and screenshot tabs remain explicit demos.

Bounded argument decomposition and independent historical checks are implemented.
The [MS3 draft](milestones/ms3/PLAN_ms3_v2.md) still requires broader model
coverage, evaluated forecasting/uncertainty and a faithful
generated explanation. The [current ERE pilot](milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
attaches in-sample selection context; neither that report nor the factual gates
establishes the speaker's causal inference.

For illustration only, fictional values 100 in May and 110 in June support
“June was higher” and refute “June was lower.” They do not establish that a
particular intervention caused the change. This is a synthetic explanation,
not a FRED result. Actual evidence must retain series, dates and provenance.

<a id="philosophy"></a>
## 2. Philosophy and boundaries

Evidence acquisition must not depend on the desired conclusion. Retrieval ranks
candidate definitions; grounding accepts a semantic interpretation; verification
executes reviewed arithmetic. A fluent model response cannot repair the wrong
metric or override the calculation. Rank scores are not truth probabilities.

Keep interpretation errors, source/data failures, calculation errors and
explanation errors separately visible. Missing evidence, ambiguous meaning,
unsupported causal inference and provider outages are different outcomes.
A non-decision can be correct; abstaining on everything does not demonstrate a
useful product. No component should invent certainty to avoid an abstention.

“Antagonist” means challenging weak reasoning, not forcing disagreement. When
evidence supports a statement, report that. Future opposing agents may have no
legitimate case to make. Neither symmetry of prose nor source counts prove truth.
A reduction in human confirmation bias remains a research hypothesis requiring
its own study; technical citation tests do not establish that outcome.

<a id="journey"></a>
## 3. The full user journey

| Stage | Implemented today | Proposed MS3 extension |
|---|---|---|
| Receive input | One person’s argument in Single claim mode; reference date/time zone | Discussion/forum input stays separate |
| Interpret | Jev statements/links/context, per-claim selections and typed compiler | Broader independently evaluated wording coverage |
| Retrieve | Per-subclaim metadata candidates and indexed exact-ID/phrase lookups; local active reranking, recorded cloud mode off | Broader quality evaluation and cloud trained-reranker delivery |
| Verify | Independent claim IDs/results, exact FRED observations, arithmetic and partial failures | Preserve these semantics when expanding ERE |
| Assess reasoning | Factual gates and exact-profile eligibility; asserted relationship stays unassessed | Bounded inference analysis, separate from premise truth |
| Add statistical evidence | Frozen monthly CPI-growth → UNRATE selection report after passed facts; explicit unsupported/error states | Eligible forecast and matched predictive-information report, with evaluated uncertainty |
| Explain | Calculation-generated text and evidence view | Generated evidence-linked explanation that preserves values and limitations |
| Inspect/correct | Parent argument editing/rechecking, subclaim evidence, ERE report details and unresolved items | Wider ERE coverage and generated explanation |

Retrieve candidate definitions before accepting a final metric interpretation.
The Jev argument extractor precedes that per-claim flow; it does not replace
semantic validation. A claim about a past cause must not silently turn into an
unrelated forecast. Request forecasts explicitly and label predictive context.

The hosted app has Firebase Google sign-in and API allowlist enforcement, but no
saved analysis/profile or persistent discussion history. An evidence graph
can be ordinary typed records; it does not require a graph database or neural
network. OCR, public commenting and debate agents are separate future work.

<a id="architecture"></a>
## 4. Architecture: implemented and proposed

### 4.1 Full-product logical architecture

The product direction is input → source-linked claims and relationships →
accepted interpretations → evidence and calculations → inference/statistical
assessment → inspectable explanation. Optional debate agents can later consume
the same evidence package. A logical stage is not necessarily a separate service.
The [MS3 runtime design](milestones/ms3/PLAN_ms3_v2.md#4-runtime-design-and-boundaries)
is the detailed proposal; full formal ASPIC+ reasoning is not required by it.

### 4.2 Current deployment and request path

Current preparation: explicit metadata refresh → committed catalog → one-off
clean/chunk/embed ingestion → Chroma server. Ingestion does not refresh the
catalog or need a FRED key. Local request path: browser → Nginx → analysis API
→ Jev argument extraction → per-claim metadata RAG/reranker → Jev selections
→ typed compiler → exact FRED observations → independent deterministic results
→ separate factual gates → optional internal ERE report → separately displayed
statistical context. The API owns numerical acquisition; ERE reads a frozen
artifact and does not refit for the user's period.

The cloud path uses Firebase Hosting → configured Cloud Run API with Firebase
ID-token/allowlist enforcement → Cloud Run RAG and optional private ERE.
Chroma runs on a VM and ingestion is a Cloud Run job. The
[November 11 evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records a real factual request and ERE bundle loading, not an end-to-end ERE
diagnostic request. Cloud RAG disables the trained reranker.

### 4.3 Runtime components

| Component | Implemented boundary |
|---|---|
| `apps/web` | React/TypeScript review workspace; static export served by local Nginx or Firebase Hosting, with runtime API/auth configuration |
| `services/api` | FastAPI orchestration, retrieval/observation clients, verifier, factual gates and bounded ERE adapter/client |
| `services/ere` | Optional read-only frozen-report service with its own lock and Docker image; no provider credentials |
| `services/rag_api` | Metadata search, embeddings and optional active MiniLM reranking |
| `chroma` Compose service | Persistent server with volume at `/data`; no host port |
| `ingest` Compose job | Same RAG image; waits for Chroma, builds/reuses index, exits |
| `ml` | Grounding/period logic, reranker exporter and offline ERE snapshot/selection/artifact package; scientific dependencies are optional |
| `packages/contracts` | Executable Python models, JSON schemas and generated consumer types |
| Separate experiment training project | Locked CPU MiniLM training job; never imported by production |

RAG/ingestion use `CHROMA_URL`. Embedded Chroma remains an alternate local/test
mode when unset, not the Compose topology. The [architecture guide](architecture/current-technical-architecture.md)
contains code links, interfaces and current limits. The original plan's
`services/ere_api/` path was superseded by the implemented `services/ere/`.
The [Vertex ERE entrypoint](../services/ere/vertexpipeline/README.md) now runs
snapshot/selection/validation. Forecast evaluation and tracked MiniLM cloud
training remain unfinished.

### 4.4 A compatibility envelope

Catalog fingerprint, document policy, encoder revision, collection identity,
reranker files/policy, parser/verifier versions and observation provenance identify
different boundaries. Contract 0.10.0 carries only part of that envelope; it is
not a complete replay archive. Validate compatibility before using an artifact.
See [compatibility](architecture/compatibility-envelope.md). ERE has separate
profile, method, snapshot, run and raw report-hash identities. Chronological
evaluation splits and forecasting artifacts remain future work.

<a id="trained-model"></a>
## 5. The actual trained model

MiniLM cross-encoder `cross-encoder-16cd8f0835fdc919` performs the project-trained
request-time ranking. It scores query/metadata pairs and reorders up to five candidates
under `preserve-rules-dollar-basis-v2` in local active mode. The recorded cloud
deployment has this reranker off. Frozen EmbeddingGemma produces retrieval
vectors and was not trained by this project. Jev 1.14.0 is the external
extractor; the typed compiler applies reviewed semantic constraints.

`active` reorders, `shadow` compares without changing ordering, and `off` skips
loading. Missing/incompatible weights, failures or contention preserve retrieval
with disclosed fallback. Candidate relevance cannot select an unreviewed metric
or grant verdict authority. The logistic selector and verdict tree are
[retired](research/retired-models.md); original formulas and decisions remain in
the pinned historical guide and [D17/D18](decisions/README.md).

Training uses the [separate locked CPU project](../experiments/harel/semantic-grounding-2026-10/TRAINING.md).
The [exporter](../ml/src/antagonist_ml/training/export_reranker.py) creates immutable
hash-validated artifacts; RAG loads them read-only. [Model handoff](milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md)
also documents the released checkpoint. Training never runs during requests.

Jev regression replays and selected live checks are recorded, while fresh
independent extraction acceptance remains open. A typed
output is not proof of meaning. The ERE service consumes a fitted model-selection
report; forecasting methods and held-out evaluation still require research.
In particular, an external extraction API alone does not
satisfy the proposed project's own cloud-training workflow. Keep extractor,
reranker and ERE provenance separate. See [model card](research/model-card.md).

<a id="data"></a>
## 6. Data and RAG

### 6.1 Why FRED first

FRED remains the provider for current code and the MS3 draft. Catalog membership
does not establish compatible geography, units, frequency or statistical method.
Source metadata is available for 1,000 series; full numerical histories are not
stored in the search index. Additional providers remain deferred.

### 6.2 Data products

| Product | Existing storage / use |
|---|---|
| Metadata | Committed `configs/fred_catalog.json` plus reviewed semantic configuration |
| Cleaned chunks/vectors | Versioned Chroma collections; current catalog yields 1,288 chunks |
| Live observations | Exact values fetched for a claim, retained in its response; no history database |
| Regression/research evidence | Explicit datasets and dated captured observations, not runtime fallbacks |
| Model artifact | Ignored local weights or versioned release, with immutable manifest |
| DVC backup | Restorable metadata-index snapshot and manifest, not model weights or all observation histories |

### 6.3 Chunking policy

Sentence chunks target 120 words of notes, retain one-sentence overlap when it
fits and repeat series definitions. Collection identity includes catalog,
embedding and document-policy fingerprints. Search groups chunks by series;
metadata relevance is not numerical evidence. [Policy](../configs/chunking_policy.yaml)
and [implementation](../services/rag_api/chunking.py) define details.

### 6.4 Stored versions and recovery

The original Chroma-only/no-files/no-manifests proposal was superseded by
[D16](decisions/D16-fred-1000-examples.md), [D19](decisions/D19-chunked-metadata-integration.md)
and the DVC index backup. Ingestion reuses complete chunk sets, rebuilds incomplete
series and preserves differently versioned collections. Use the
[data card](research/data-card.md) and [restore runbook](../infra/runbooks/restore.md).
Do not follow historical embedded-store mount commands for the server deployment.

### 6.5 Live observations, recorded runs and ERE histories

Runtime FRED observations have acquisition/realtime provenance. Later revisions
can change a fresh result; retrieval today does not reconstruct first-release
history. Recorded real runs and synthetic fixtures remain labeled, never silent
fallbacks. The ERE pilot has a separate immutable seven-series monthly snapshot
with raw hashes and vintage/acquisition provenance. It is prepared by
`antagonist_ml.ere.runner`, not the point-fetch client or metadata DVC snapshot.
The [MS3 proposal](milestones/ms3/PLAN_ms3_v2.md#8-ere-data-experiments-and-artifacts)
still requires chronological evaluation splits, broader coverage and remote
artifact publication/recovery.

### 6.6 Source access and permitted use

Keep credentials server-side and configure access through documented runbooks.
Provider availability does not establish permission to redistribute every series.
The original source-use references remain in the pinned guide; any new dataset
release needs an actual source/context review, not an inferred approval from
this documentation update. Preserve the FRED attribution already required by
the project's source-use policy.

<a id="agents"></a>
## 7. Agents and explanation

The proposed required explanation component consumes validated evidence and
preserves numbers, dates, units, citations and uncertainty. Failed narrative
validation must leave the structured results available. It is not a Support/
Refute/Arbiter system.

Debate agents remain optional after required MS3 integration. They would receive
one shared versioned evidence package, cite valid IDs and expose limitations.
No forced opposing case, side-private evidence expansion, global truth vote or
causal conclusion from a trend is allowed. Evidence expansion would return through
the shared validation layer. These principles do not imply agents are implemented.
See [future agent record](architecture/future/FUT-003-agents.md).

<a id="layout"></a>
## 8. Repository layout and documentation

### 8.1 Long-lived repository structure

Current paths include `apps/web/features`, `apps/web/state`, `apps/web/api`,
`services/api/src/antagonist_api`, flat `services/rag_api`,
`ml/src/antagonist_ml`, `packages/contracts/src/antagonist_contracts`, `configs`,
`infra/runbooks`, `tests`, `scripts`, `experiments/<person>` and `docs`.
Each Python project has its own environment; there is no root `pyproject.toml`
or `uv.lock`. The frontend has its native package/lock files. [Repository map](../README.md#repository-structure)
and [environment guide](engineering/environment-setup.md) cover actual paths.

The original target tree is preserved in the pinned prior guide. New MS3 file
paths are labeled **new/proposed** in the plan; do not create empty services just
because the logical architecture has a box.

### 8.2 What belongs where

Runtime code belongs in reusable packages/services; experiments may depend on
those packages, production must not import personal experiment directories.
Contracts define boundaries, configs contain non-secret reviewed policy, and
research documents contain evidence with limits. Large weights/data remain in
versioned artifact storage rather than Git. Dated milestone evidence is preserved.

### 8.3 Personal experiment convention

Use `experiments/harel`, `experiments/martin`, or `experiments/pam` with a dated
question, data/environment, command, result and limitation record. Promote
reusable code through a tested package boundary; teammates must not need the
author's notebook session.

### 8.4 Document authority

README is the entry point; current architecture/runbooks explain implemented
behavior; the SRS preserves requirement IDs and their status; tracker/decisions
record work and authority; the MS3 draft proposes future work. Official course
instructions govern assessed obligations. Latest explicit user direction governs
this collaboration. Do not infer all-team agreement from one person's audit.

Keep historical evidence unchanged. Add dated context/supersession links or link
to a pinned original, as this guide does. A refreshed page is not evidence that a
new run, training job or approval occurred.

### 8.5 Naming migration from the starter

The old `ef_*`/Evidence Forum starter is historical. Current packages use
`antagonist_api`, `antagonist_ml` and `antagonist_contracts`; RAG remains flat under
`services.rag_api` ([D08](decisions/D08-python-package-naming.md)). Current runtime
settings are in `.env.example` and Compose. Do not copy obsolete `EF_*` settings
or invent a migration still pending when executable consumers already use new names.

<a id="team"></a>
## 9. Ownership, handoffs and collaboration

### 9.1 Original and proposed division

The prior guide records MS2 Harel-model/UI, Martin-data/retrieval and Pam-runtime
workstreams and the tentative API/verifier lead. Those historical attributions
remain available in the pinned original and [D01](decisions/D01-api-verifier-ownership.md).
Harel's MS3 proposal is **Pam: cloud deployment; Harel/Martin: shared remainder**.
Individual leads/reviewers and capacity still need to be recorded; this page does
not claim either teammate agreed or completed a task.

### 9.2 Handoffs

Harel/Martin provide executable code, locked dependencies, data/task/artifact
contracts, expected resources and small offline smoke inputs. Pam provides cloud
execution, immutable outputs, service/auth interfaces and log access. A second
person exercises the handoff. Proposed details are in
[plan section12](milestones/ms3/PLAN_ms3_v2.md#12-work-packages-and-concrete-acceptance).

### 9.3 Parallel work

Agree consumer/producer schemas, failure states and representative fixtures
before coding independently. Fixtures remain explicitly synthetic and cannot
stand in for the live integration gate. Cloud smoke work and ERE investigation
can proceed alongside extraction without fixing an unsupported model too early.

### 9.4 Git workflow

`main` remains the integration branch; use focused changes and preserve submitted
milestone references and dated evidence. Follow [contribution guidance](../CONTRIBUTING.md)
and explicit user authorization. Repository access/protection state is verified
separately, not inferred from a template or an old availability note.

### 9.5 Working cadence

Record what changed, what another component can consume, what was tested and what
remains unresolved. Reviewers should be able to explain inputs, outputs,
versions and failure behavior. Harel’s sole plan audit is finished; subsequent
engineering reviews remain separate, and silence is not agreement.

<a id="ms2-plan"></a>
## 10. MS2 history and the MS3 execution plan

The October 4 work windows, fallback order and submission plan are historical
and preserved in the pinned prior guide. They must not direct today's work.
In particular, the old fallback to defer discussion extraction conflicts with
Harel's new required MS3 product scope.

The [November 4 plan](milestones/ms3/PLAN_ms3_v2.md) is the detailed next-step
draft: it maps code changes, interfaces, owners, dependencies, research gates,
training/deployment and verification. Extraction and the narrow ERE diagnostic
are implemented; forecasting method choice needs bounded investigation; explanation is required and debate is optional.
Product sequencing and course engineering obligations are tracked separately.
No old MS2 checkbox or newer plan section constitutes a completed implementation.

<a id="runtime"></a>
## 11. Startup, environments and configuration

### 11.1 Environments

API/ML, RAG and ERE serving use separately pinned Python projects. Offline ERE
fitting uses the ML project's optional locked scientific extra. The frontend uses
Node for builds and Nginx for static runtime. The selected reranker training has its
own locked CPU container. Follow [environment setup](engineering/environment-setup.md)
and executable manifests, not the old starter's proposed Python range.

### 11.2 Startup

`make run` is implemented as `docker compose up --build -d`; the root README also
provides direct Compose and optional just commands. Prerequisites include runtime
backend Jev/FRED credentials and downloaded/reproduced reranker weights for
active reranking. Ingestion
reads committed metadata and does not require FRED access; an initial encoder
download still needs network access.

Compose starts Chroma → successful ingestion → ready RAG → live API process →
web. A separate API readiness request probes real retrieval/grounding/FRED/
verification. An API liveness response alone does not prove full analysis works.
To enable ERE context, configure the verified report bundle and API
`ERE_API_URL=http://ere:8003`, then start the `ere` profile. The service is optional
for factual verification; its own readiness checks the frozen artifact.
Use [startup](../infra/runbooks/startup.md) and [troubleshooting](../infra/runbooks/troubleshooting.md).

### 11.3 Modes

Real API analyses report `live`; browser demos remain explicitly scripted.
Legacy `fixture`, `snapshot` and `disabled` contract vocabulary does not imply
selectable production modes. Saved real responses are recorded evidence, not a
live fallback. Missing reranker weights trigger disclosed retrieval fallback,
while required RAG/FRED failures remain operational errors.

### 11.4 Configuration and artifacts

Current consumers use `JEV_API_KEY`, `FRED_API_KEY`, `RAG_API_URL`, `CHROMA_URL`,
`RERANKER_MODE`, `RERANKER_MODEL_PATH`, optional `ERE_API_URL` and `ERE_BUNDLE_PATH`. See `.env.example`, Compose and service
READMEs for defaults and additional settings. Never put secrets in browser
bundles. Host/container addresses differ; test actual proxy/service paths.

### 11.5 Logging and persistence

Persist the Chroma volume and load immutable model files read-only. Logs use
correlation/analysis IDs, stages, versions, outcomes and durations rather than
keys or unnecessary raw user text. API responses retain fetched observations;
there is no application history database. Cloud identities, logging and ERE
artifact promotion are proposed MS3 work, not supplied by local Compose.

<a id="delivery"></a>
## 12. Testing and delivery evidence

Unit/contract tests, API/RAG integration, exact arithmetic regressions, frontend
build/runtime guards, browser checks and isolated Nginx-to-API integration exist.
See [tests](../tests/README.md) and [CI](../.github/workflows/test.yml). Isolated
external test sources do not establish live FRED availability or cloud access.

[Research chronology](research/evaluation-report.md) separates ranking quality,
full-pipeline development coverage and provider failures. A training curve does
not prove an API flow; a passing API test does not prove held-out model quality.
A clean-machine reproduction requires its own recorded evidence.

The original MS2 presentation/submission plan is preserved in the pinned guide.
The current [MS3 verification proposal](milestones/ms3/PLAN_ms3_v2.md#14-verification-and-integrated-demonstration)
focuses on technical behavior: one actual request trace, evidence integrity,
meaningful failures, a real trained/deployed artifact and reproducible execution.
This guide adds no new submission checklist or claimed test results.

<a id="future"></a>
## 13. Future milestones and expansion rules

The original progression deferred broad deployment to a later milestone; it
must not obscure the actual MS3 brief's cloud training/serving/workflow/monitoring
requirements. The new plan maps those obligations separately from product logic.
Current scope categories:

| Category | Work |
|---|---|
| Implemented | Jev argument/subclaim verification, factual gates, narrow frozen ERE diagnostic, evidence UI, local active reranker, containers/CI, Firebase access/Hosting, cloud services/logging, Vertex ERE bundle pipeline and six tracked Vertex/W&B MiniLM training runs |
| Remaining MS3 work | Independent extraction acceptance, broader inference/ERE coverage, held-out forecasting/uncertainty, generated explanation, cloud reranker promotion and operational acceptance |
| Optional after required integration | Support/Refute/Judge agents |
| Deferred | OCR, additional providers, persistent profiles/public discussions/moderation, unrestricted formal/causal reasoning and automatic retraining |

A capability needs ownership, inputs, contracts, tests, operational fit and
capacity before promotion. [Future records](architecture/README.md#remaining-ms3-architecture)
retain stable FUT IDs. The draft is subject to the team's actual recorded
review decisions; it is not evidence that everyone has finished their audit.

<a id="references"></a>
## 14. Decisions, risks and source basis

### 14.1 Decisions still open

Use [plan section15](milestones/ms3/PLAN_ms3_v2.md#15-decisions-still-open-and-scope-recovery)
for the original provider, ERE task/model, coverage, evaluation and hosting proposals;
the [tracker](PROJECT_TRACKER.md) records which slices now exist and which decisions
remain open. Use the [decision index](decisions/README.md) for historical
authority. Old model/runtime/catalog questions may have implementation records
without a formal teammate-approval record; keep that distinction.

### 14.2 Principal risks

The key risks are too much scope for three people, incorrect semantic mapping,
synthetic-family leakage, unavailable or unsuitable histories, revised-data
backtests mistaken for historical information sets, and model/contract drift.
The plan responds with bounded extraction, explicit eligibility, frozen data and
splits, shared transforms, artifact checks, early cloud smoke and clear failures.
Forecast usefulness is not causal identification. Cloud success is not model
quality. Neither must erase the other from the acceptance discussion.

### 14.3 Source basis and evidence limits

The [pinned prior guide](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/PROJECT_GUIDE.md)
retains the original October 4 MS2/course/starter/FRED/tool references and dated
claims. The maintained implementation view uses linked code, contracts and
recorded reports. The [MS3 source mapping](milestones/ms3/PLAN_ms3_v2.md#3-course-engineering-obligations-and-technical-ta-feedback)
separates course requirements, Javier's written technical feedback and Harel's
requested product direction. No new deployment, training, live verification,
annotation approval or human-outcome measurement occurred through this rewrite.
