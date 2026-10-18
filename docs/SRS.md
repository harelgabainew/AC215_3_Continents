# The Antagonist — Software Requirements Specification

**October 18 current implementation:** [D22](decisions/D22-active-reranking-and-model-retirement.md)
retires the logistic series selector and decision-tree verdict classifier.
MiniLM now actively reorders RAG candidates under a versioned rule/dollar-unit
policy; exact-ID/alias grounding and deterministic verification remain.
Contract v0.7.0 adds ranking provenance and removes the old shadow verdict.
See [validation and limitations](milestones/ms2/reranker-active.md). Earlier
dated entries below remain planning/implementation history; they do not describe
the current model inventory. Independent evaluation and team acceptance remain open.

**October 17 reranker implementation note:** [D21](decisions/D21-shadow-series-reranker.md)
permits optional learned shadow scoring inside RAG. `/search` still returns the
original candidate records; analysis contracts and verifier authority are
unchanged. The [validation report](milestones/ms2/reranker-shadow.md) records
implementation evidence, not completion of FUT-001 or approval for automatic
series selection. The dated requirements baseline below is retained.

**October 17 frontend update:** `apps/web` is the canonical review workspace,
with live single-claim analysis, evidence inspection and explicit discussion/image
demos. The legacy frontend and approved unused components/dependencies were
removed after baseline checks; demos and the reserved navigation menu remain.
[D20](decisions/D20-canonical-frontend.md) and the
[release record](milestones/ms2/frontend-integration-2026-10-17.md) supersede earlier
frontend plans below. Generated perspectives, extraction and OCR remain backend
gaps. Broader team acceptance and milestone submission are still separate tasks.

**October 16 integration update:** [D19](decisions/D19-chunked-metadata-integration.md) combines sentence-chunked metadata retrieval with the pinned catalog and complete-chunk readiness checks. The analysis API continues to own validated FRED observation requests; the deterministic verifier remains authoritative. Earlier planning text below is historical where superseded.

| Document field | Value |
|---|---|
| Document ID | ANT-SRS |
| Version | 1.0 — planning baseline for team review |
| Prepared | October 4, 2026 |
| Repository | `the-antagonist` — one repository across all milestones |
| Team | Harel, Pam, Martin |
| Current implementation phase | MS2: FRED-first, reproducible end-to-end foundation |
| Companion documents | [Project guide](PROJECT_GUIDE.md), [Project tracker](PROJECT_TRACKER.md), [README](../README.md) |

> **Interpretation:** “shall” specifies required behavior at the requirement's delivery phase. It does not state that the behavior is implemented. Full-product requirements are not all due in MS2. Proposed owners and unresolved technical choices remain explicit in the tracker. This document is an engineering specification, not the course rubric.

## Contents

**2026-10-15 modeling clarification:** [D18](decisions/D18-verdict-model-target.md)
supersedes the baseline plan's series-selection target as the primary learned
task: classify SUPPORTED, REFUTED, NO_CONCLUSION or OUT_OF_SCOPE using the claim
interpretation and evidence. Harel explicitly retained the deterministic verifier
as the final authority while evaluating the model. The earlier series selector
may remain an upstream helper. See [implementation and limits](milestones/ms2/verdict-model.md).

1. [Purpose and product definition](#purpose)
2. [Scope and delivery phases](#scope)
3. [Actors and ownership](#actors)
4. [System boundaries and terminology](#boundaries)
5. [Functional requirements](#functional)
6. [Data and interface requirements](#contracts)
7. [Quantitative verification semantics](#semantics)
8. [Model and evaluation requirements](#model)
9. [Non-functional requirements](#nonfunctional)
10. [Acceptance and traceability](#acceptance)
11. [Change control and source basis](#change)

<a id="purpose"></a>
## 1. Purpose and product definition

The Antagonist is a web application for inspecting factual claims in economic discussions. Its full design is:

**submitted material → atomic claims → structured interpretation → neutral evidence retrieval → claim-level verification → shared evidence record/graph → Support and Refute cases → evidence-constrained Arbiter synthesis.**

The learned component is the **Claim Grounding Model**. It maps language to a structured, executable claim and selects appropriate indicators. Authoritative data provides observations; supported numerical comparisons are executed by a deterministic verifier. The full model architecture can later include learned claim–evidence relationships and multi-evidence aggregation. Those components must have suitable supervision and evaluation before becoming trusted decision makers.

The product's motivation is to make contrary and qualifying evidence inspectable, rather than to maximize agreement with the user. A reduction in confirmation bias is a hypothesis to evaluate, not a demonstrated property of a shared-evidence design. Neither the number of sources nor the rhetoric of an agent constitutes factual proof.

The application evaluates **specified factual propositions**, not people's intelligence, integrity, political preferences, or the overall merit of a political actor or policy. Opinions, recommendations, forecasts, and causal claims that exceed the implemented evidence method must not receive fabricated factual verdicts.

<a id="scope"></a>
## 2. Scope and delivery phases

### 2.1 Requirement phase labels

| Label | Meaning |
|---|---|
| **M2-C** | MS2 project requirement supporting the published infrastructure/retrieval/app deliverables. Some safeguards are our implementation choices rather than explicit rubric wording. |
| **M2-T** | Additional team commitment for MS2: the trained baseline and bounded numerical verification. |
| **M2-S** | Optional MS2 extension, undertaken only after core delivery is stable. |
| **FUT** | Full-product requirement scheduled after MS2 through an explicit future milestone plan. |

The course places baseline training under its vision/other-team section. We independently choose to start a trained baseline because our hybrid architecture needs one. Javier should confirm assessment expectations; this specification must not be read as inventing extra course requirements.

### 2.2 MS2 scope

The required integrated path accepts an English single quantitative claim about a reviewed, bounded catalog of U.S. national FRED indicators. It retrieves indicator context from Chroma, grounds the claim, fetches the exact observations from FRED at analysis time, executes a supported comparison, and returns inspectable evidence or an explicit abstention. Only metadata is stored locally, in the Chroma index; observations are not stored, and point-in-time (vintage) reconstruction is out of scope (D14).

Start with exact monthly point comparisons. Annual averages, absolute/percentage changes, and a short-discussion extractor may be added when their semantics and tests are approved. Catalog size, period range, allowed operators, and supported aggregation are configuration, not unlimited promises. A planning range of approximately 10–20 reviewed indicators is proposed; a smaller, well-tested catalog is preferable to unvalidated breadth.

The new frontend is rebuilt in this repository. The previous hosted demonstration remains unchanged as a UX reference. Its scripted results are not training labels, data snapshots, or integration evidence.

### 2.3 Full-product scope

Later releases can add discussion decomposition, deduplication, relational evidence graphs, richer supervised parsing, evidence relationship models, calibrated uncertainty, additional providers such as Census and USAspending, screenshot text extraction with user review, the constrained agents, and evidence-linked discussion features.

A future capability is not accepted merely because a directory, prompt, or button exists. Each requires data, an interface, evaluation, operational controls, and a delivery gate.

### 2.4 Non-goals for MS2

MS2 does not promise unrestricted economic questions, all FRED series, a local or point-in-time (vintage) observation store, claims about what was known on a past date, cross-provider causal inference, image authenticity assessment, arbitrary web crawling, an autonomous multi-round debate system, graph neural network training, user accounts, public commenting, or production-scale Kubernetes deployment. Future course infrastructure requirements must be reconciled with the then-current rubric rather than assumed from this document.

<a id="actors"></a>
## 3. Actors and ownership

| Actor | Responsibilities and permissions |
|---|---|
| Reader | Submits supported text; inspects interpretations, evidence, calculations, and abstention reasons. Does not alter provider observations. |
| Harel | Repository setup; model generation/training/evaluation and inference adapter; frontend/UI; coordinates interface integration. |
| Pam | Environment and dependency management; Docker/Compose; service networking, mounts, runtime startup, and reproducibility runbooks. |
| Martin | Catalog, metadata acquisition, preprocessing, metadata/chunking, embedding/index creation, Chroma, retrieval, analysis-time FRED observation client. |
| API/verifier lead | Proposed: Martin, with Harel as semantics/integration reviewer; confirm decision D01 before treating this as a settled assignment. |
| Reviewer | Runs or reviews evidence from another member's implementation; checks the consuming component; can explain the design. |
| TF/evaluator | Uses the documented repository and artifacts, observes the demonstration, and questions all members. |
| Future agents | Read an immutable shared evidence package; return schema-constrained arguments/synthesis. They cannot edit observations or grant themselves new tools. |

Primary ownership is not exclusive code ownership. Every workstream has a handoff and a second person's understanding check.

<a id="boundaries"></a>
## 4. System boundaries and terminology

### 4.1 Logical components

The initial deployment has a frontend, an API, and the RAG API, which embeds Chroma. The Chroma index is filled beforehand by the RAG API's ingestion notebook. Training is a separately invokable job, not a job that runs on every web request. Contracts are a shared package, not a deployed service. There is no local numerical observation store: the API fetches observations from FRED when a claim is analyzed (D14).

### 4.2 Important distinctions

| Term | Meaning in this project |
|---|---|
| Claim | An assertion whose metric, population, place, time, and predicate must be interpreted before checking. |
| Grounding | Mapping language to a compatible indicator and executable semantic representation. |
| Evidence | Retrieved observations and metadata with recorded provenance, not an agent's prose. |
| Retrieval score | Ranking signal for metadata candidates; not a probability that the claim is true. |
| Chroma index | The persistent Chroma collection of cleaned, embedded series metadata. It is the only stored data: re-running ingestion updates it in place by series ID, and it contains no observation values (D14). |
| Vintage | A provider-defined historical state/revision of data. Retrieval time alone does not prove historical availability. Vintage reconstruction is out of scope (D14). |
| Verification | Applying an approved logical/numerical operation to comparable evidence. |
| Abstention | A deliberate non-decision because interpretation, evidence, or method is inadequate. |
| Operational failure | A technical failure such as missing artifacts or unavailable services; not evidence that a claim is false. |
| Evidence graph | Records linking claims, observations, calculations, and relations. It does not imply a graph neural network. |
| Synthetic fixture | Clearly artificial data for testing interfaces. Never represented as FRED observations. |
| Analysis-time observation | A value fetched from FRED for a specific claim, with retrieval time and FRED's `realtime_start`/`realtime_end`. Traceable but not replayable: FRED may later revise it. |
| Recorded run | A saved real request/response used as a demo backup. It is labeled as recorded and is not a data store. |
| Natural claim | Claim collected from an actual, attributable source with permission/context recorded. A team-authored example is not relabeled “natural.” |

### 4.3 Trust boundaries

User text and external metadata are untrusted content. They cannot change system instructions, invoke arbitrary code, select arbitrary filesystem paths, or replace a data/version manifest. A model prediction is a proposal for interpretation, not authority to bypass semantic checks. The browser does not receive source API keys, model weights, or direct write access to Chroma.

<a id="functional"></a>
## 5. Functional requirements

### 5.1 Identity, documentation, and lifecycle

| ID | Phase | Requirement and observable acceptance condition |
|---|---|---|
| REQ-ID-001 | M2-C | New product-facing documentation and UI shall use **The Antagonist**, the repository shall be named `the-antagonist`, and team references shall use **Pam**. Historic artifacts can preserve their original names with an archive note. |
| REQ-ID-002 | M2-C | The repository shall support all milestones. A reviewed `main` integration history and milestone submission branches/artifact records shall preserve prior submissions without requiring a new repo per milestone. |
| REQ-ID-003 | M2-C | README, SRS, project guide, and tracker shall distinguish implemented, fixture-only, planned, and deferred behavior. A claim of completion shall link to implementation/test evidence. |
| REQ-ID-004 | M2-C | Personal experiment folders shall be `experiments/harel/`, `experiments/pam/`, and `experiments/martin/`. Runtime services shall not import from them. |

### 5.2 Inputs and claim handling

| ID | Phase | Requirement and observable acceptance condition |
|---|---|---|
| REQ-IN-001 | M2-C | The API shall accept nonempty English text as a single claim with an explicit input type; the initial adopted contract limit is 8,000 characters. Blank/oversized/invalid payloads shall fail validation. |
| REQ-IN-002 | M2-T | Processing shall preserve the submitted wording separately from its normalized interpretation, so the user can see what was actually checked. |
| REQ-IN-003 | M2-T | Relative dates or underspecified temporal comparisons shall be resolved only using an explicit, recorded reference/aggregation policy; otherwise the result shall request clarification or abstain. |
| REQ-IN-004 | M2-T | The system shall distinguish `in_scope`, `ambiguous`, `out_of_scope`, and `not_verifiable`. Unsupported causal inference or an opinion shall not be mislabeled as a factual refutation. |
| REQ-IN-005 | M2-S | Short-discussion mode shall extract bounded atomic claims with source-text spans and indicate the extraction limit. It shall not claim that sentence splitting alone guarantees complete atomic-claim extraction. |
| REQ-IN-006 | FUT | Screenshot input shall preserve extracted text, uncertainty, and user corrections before verification; a screenshot containing text shall not be presented as image-authenticity analysis. |

A schema supporting `input_type=discussion` is not evidence that discussion extraction works. Until REQ-IN-005 is implemented, that option must be hidden, disabled, or explicitly rejected with an unsupported-capability response.

### 5.3 Data acquisition and storage

| ID | Phase | Requirement and observable acceptance condition |
|---|---|---|
| REQ-DAT-001 | M2-C | The ingestion pipeline shall use a reviewed FRED catalog with series identifiers, definitions, provider identity, frequency, units, seasonal adjustment, and allowed verification operations. An unreviewed candidate catalog shall remain labeled as such. |
| REQ-DAT-002 | M2-C | The pipeline shall acquire series **metadata** only, clean it in memory, and write it directly to the Chroma index. No raw downloads, normalized files, manifests, or observation values are stored (D14). |
| REQ-DAT-003 | M2-C | The Chroma index shall be identifiable from its collection name (which names the embedding model) and the code commit that built it (pinned model revision, cleaning rules, document policy). Secrets shall never be stored or logged. |
| REQ-DAT-004 | M2-C | Re-running ingestion shall not duplicate records: the index is updated in place by series ID. Earlier index states are not kept; reproducing one means rebuilding from the same code commit (D14). |
| REQ-DAT-005 | M2-C | Every observation returned to a consumer shall be fetched from FRED at analysis time and retain series ID, observation period, value/null status (missing stays missing, never zero), units, provider, retrieval time, and FRED's `realtime_start`/`realtime_end`. Claims about historical vintages (what was known on a past date) are `not_verifiable` in MS2. |
| REQ-DAT-006 | M2-C | The pipeline and the analysis-time observation client shall fail clearly on missing credentials, malformed responses, unavailable provider, or incompatible data. Retries shall be bounded and logged; a failed ingestion run shall fail visibly rather than report success, and a failed observation fetch is an operational failure, not a verdict. |
| REQ-DAT-007 | M2-C | Data distribution decisions shall record source-use/attribution review. The existence of a FRED API endpoint shall not be treated as permission to redistribute every underlying series. |
| REQ-DAT-008 | FUT | Additional providers shall integrate through versioned adapters and documented unit, geography, period, population, revision, and provenance mappings. Multiple hosts of the same underlying observations shall not count as independent corroboration. |

FRED exposes series metadata and observation endpoints. The pipeline uses the metadata endpoints; the API uses the observations endpoint per claim. The exact catalog remains team implementation work. [F1][F2] Series revisions (for example, the weekly re-estimation of the Chicago Fed NFCI) mean an analysis-time value can differ from an earlier one; this is accepted and disclosed rather than tracked (D14). Source-use review is necessary because provider access does not remove underlying series restrictions. [F3]

### 5.4 Retrieval and grounding

| ID | Phase | Requirement and observable acceptance condition |
|---|---|---|
| REQ-RET-001 | M2-C | The pipeline shall create metadata documents/chunks using a documented policy. Each chunk shall retain its series identity, definition, unit, and frequency context. |
| REQ-RET-002 | M2-C | The system shall embed those documents and build a persistent Chroma collection whose name identifies the embedding model. The model revision and document policy are pinned in code and `configs/chunking_policy.yaml`; no separate manifest is kept (D14). |
| REQ-RET-003 | M2-C | A query shall retrieve top-K candidate contexts from the real built index, returning scores with their score type and provenance. Save at least one actual query→context artifact and its logs. |
| REQ-RET-004 | M2-C | Query embeddings and stored document embeddings shall use compatible revisions and dimensions. An incompatible model/index/catalog combination shall fail readiness or analysis rather than continue silently. |
| REQ-RET-005 | M2-T | Candidate acceptance shall consider semantic compatibility, not rank alone. Similar words shall not override incompatible units, populations, geographic coverage, or time definitions. |
| REQ-GRD-001 | M2-T | A `ClaimGrounder` shall produce a versioned `ClaimSpec` containing the accepted indicator or unresolved fields, periods, operator, aggregation, and claimed quantity where relevant. |
| REQ-GRD-002 | M2-T | Harel shall provide at least one reproducibly trained grounding-related baseline, its artifact/label map, evaluation report, and an inference loader. Frozen embedding retrieval alone shall not be described as custom model training. |
| REQ-GRD-003 | M2-T | The API shall call the inference interface rather than a training notebook. Rule-based fallback, trained-model use, and fixture behavior shall be distinguishable in run metadata/UI disclosures. |
| REQ-GRD-004 | FUT | Multi-task parsing/retrieval and claim–evidence aggregation shall be introduced through documented experiments and versioned contracts, not by changing the meaning of existing confidence or label fields silently. |

Chroma is used to retrieve metadata context; it is not the authoritative store of numerical truth. It runs embedded in the RAG API (persistent local files), not as a separate server. [T1]

### 5.5 Numerical verification and abstention

| ID | Phase | Requirement and observable acceptance condition |
|---|---|---|
| REQ-VER-001 | M2-T | Accepted claims shall fetch exact observations from FRED by indicator and period at analysis time; approximate text retrieval shall not invent or interpolate factual values. |
| REQ-VER-002 | M2-T | Every `SUPPORTED` or `REFUTED` quantitative result shall include eligible evidence and a deterministic calculation whose input IDs all exist in the displayed evidence. |
| REQ-VER-003 | M2-T | Missing values, ambiguous aggregation, unsupported transforms, incomplete required periods, incompatible units, and unsupported zero/negative-baseline operations shall cause clarification or `INSUFFICIENT_EVIDENCE`, with a reason code. |
| REQ-VER-004 | M2-T | The verifier shall apply the approved arithmetic policies in section 7. Changing a policy shall version the verifier and regenerate affected labels/tests. |
| REQ-VER-005 | M2-T | The result shall distinguish factual evidence insufficiency from an unavailable service or unimplemented pipeline; technical failures shall not become `REFUTED` results. |
| REQ-VER-006 | M2-T | One analysis shall use a consistent Chroma index under contract v0.1.0, and all observations in one analysis shall come from the same retrieval. Model/catalog compatibility and index mapping shall be checked. |
| REQ-VER-007 | FUT | `CONFLICTING` evidence shall be a separate, defined state introduced in a contract update. Different periods/definitions, missing evidence, or one true and one false claim shall not automatically produce this state. |

### 5.6 API and frontend

| ID | Phase | Requirement and observable acceptance condition |
|---|---|---|
| REQ-API-001 | M2-C | The API shall expose input/output schemas and a bounded analysis endpoint. JSON examples and generated schema shall agree with executable contract definitions. |
| REQ-API-002 | M2-C | Liveness shall report process health; readiness shall check required runtime resources. A running fixture/API process alone shall not report readiness for real analysis. |
| REQ-API-003 | M2-C | Errors shall contain an actionable code/message. Invalid shape, unavailable infrastructure, unimplemented features, and successful semantic abstention shall remain distinguishable. |
| REQ-API-004 | M2-C | The UI and API shall exchange actual requests/responses. A new frontend shell alone, with no backend interaction, shall not constitute the submitted app skeleton. |
| REQ-UI-001 | M2-C | Harel shall rebuild the UI within this repository, retaining the earlier prototype's intended experience rather than copying scripted answers into a purported real backend. |
| REQ-UI-002 | M2-T | A result shall display submitted claim, interpreted metric/period/aggregation, evidence values/units, calculation, status/reason, source, observation retrieval time, and model mode. |
| REQ-UI-003 | M2-C | The UI shall expose empty/loading/error/unsupported states and clearly distinguish `fixture`, `live` (real FRED observations at analysis time), and recorded runs. Fixture mode shall be visibly synthetic. |
| REQ-UI-004 | M2-C | Unimplemented screenshots, discussion features, or agents shall not have controls that appear to perform a real analysis. |
| REQ-UI-005 | FUT | The discussion interface shall link claim mentions, evidence, opposing cases, and synthesis; users shall be able to inspect evidence without accepting an agent's prose. |

### 5.7 Evidence records and future agents

| ID | Phase | Requirement and observable acceptance condition |
|---|---|---|
| REQ-EVD-001 | M2-T | Claim results shall retain machine-readable links to observations and calculations so later graphs/agents can consume the records without reconstructing facts from prose. |
| REQ-EVD-002 | FUT | Deduplication shall preserve original mentions and attribution; repeated claims or repeated copies of the same source shall not multiply evidential strength. |
| REQ-AGT-001 | FUT | Support and Refute agents shall receive the same immutable claim/evidence package version. Provider selection shall not depend on a desired side. |
| REQ-AGT-002 | FUT | Agent factual assertions shall reference valid claim/evidence/calculation IDs. Both agents may report that no valid supporting or opposing case exists. Equal-length or equally favorable cases shall not be required. |
| REQ-AGT-003 | FUT | Counterarguments shall address the same normalized proposition. Qualifying a nominal increase with inflation context shall not silently change the original proposition into a different one. |
| REQ-AGT-004 | FUT | The Arbiter shall preserve verified arithmetic, separate facts from interpretation, expose uncertainty, and refuse unsupported inference. It shall not rank users, political actors, or opinions or choose a rhetorical “winner.” |
| REQ-AGT-005 | FUT | A requested evidence expansion shall return to the shared retrieval layer, create a new package version, and be visible to both agents. Side-private evidence and unbounded debate loops are prohibited. |
| REQ-AGT-006 | FUT | Agent failures shall degrade to inspectable claim/evidence results. An unavailable narrative service shall not erase valid calculations or fabricate a synthesis. |

### 5.8 Reproducible workflow and delivery

| ID | Phase | Requirement and observable acceptance condition |
|---|---|---|
| REQ-OPS-001 | M2-C | Pam shall document the selected runtime/toolchain and generate actual dependency locks. Each Python container environment shall have a corresponding `pyproject.toml`/uv lock workflow; the frontend shall have its native manifest/lockfile. |
| REQ-OPS-002 | M2-C | Deployable components shall have Docker build instructions and a composed start-to-finish workflow invoked by one documented root command after stated prerequisites. |
| REQ-OPS-003 | M2-C | Startup shall distinguish service health from job completion. The API shall not serve real analysis until index/model dependencies and FRED access (key present, provider reachable) required by the selected mode are ready. |
| REQ-OPS-004 | M2-C | Index/model persistence, paths, ports, environment variables (including the runtime `FRED_API_KEY`) shall be documented and tested on another teammate's clean checkout. |
| REQ-OPS-005 | M2-C | Logs and evidence artifacts shall record input→output, code commit, index/model/verifier versions, observation retrieval times, and actual commands; secrets and unnecessary user text shall be excluded. |
| REQ-OPS-006 | M2-C | The milestone evidence package shall include setup/run instructions, instance screenshot, pipeline logs, a retrieval example, app/backend demonstration, slides, and submission commit identification. |
| REQ-OPS-007 | M2-T | Training/evaluation shall be a repeatable documented job with run metadata. It shall not execute automatically on every app startup or HTTP request. |
| REQ-OPS-008 | M2-C | A second team member shall demonstrate or explain each major component. Review evidence shall be recorded before submission rehearsal. |
| REQ-OPS-009 | FUT | Deployment automation, monitored model promotion, rollback, retraining, and later infrastructure shall extend this repository through explicit gates and versioned artifacts. |

<a id="contracts"></a>
## 6. Data and interface requirements

### 6.1 Contract authority and migration

The supplied starter already defines typed contracts under `packages/contracts/src/ef_contracts/` at schema version **0.1.0**. Those files, when adopted, are the executable starting point. This SRS describes required behavior and identifies future extensions; it does not claim to have rewritten the schemas.

A schema change must update Python models, generated JSON schema, example payloads, producer/consumer tests, and frontend handling in the same reviewed change. Do not introduce a new field in documentation and assume strict clients will accept it. New internal identifiers should follow the approved rename decision; legacy `ef_*` imports may remain temporarily.

### 6.2 Existing contract objects

| Object | Required interpretation |
|---|---|
| `AnalyzeRequest` | Text, `single_claim`/`discussion` discriminator, optional reference date; validation does not imply every discriminator is implemented. |
| `SeriesCandidate` | Indicator metadata/context, units/frequency/adjustment, provider, chunk ID, score and score type, embedding revision. |
| `ClaimSpec` | Claim ID/text; metric/series/geography; periods A/B; aggregation/operator/quantity/unit; unresolved fields; parser version. |
| `Observation` | Observation ID, series, date, decimal/null value, units, source, provider, timezone-aware acquisition (retrieval) time, FRED `realtime_start`/`realtime_end`. The executable model still has `snapshot_id`; its replacement is a pending contract change (D14, MS2-004). |
| `Calculation` | Operation, expression, decimal result, unit, evidence IDs, and plain-language interpretation. |
| `ClaimResult` | Claim specification, eligibility, verdict/null, reasons, observations, optional calculation, and explanation. |
| `AnalysisResponse` | Schema version, analysis ID, execution mode, submitted text, snapshot ID (meaningless under D14; to be removed in the MS2-004 contract change), model version, claim results, warnings. |
| `SnapshotManifest` | Not used: nothing is snapshotted under D14. To be removed in the MS2-004 contract change. |

Index and model manifests need their own documented schemas. The data side keeps no separate manifest folder: the Chroma collection in `services/rag_api/chroma/` is the only stored data (D14). Models use versioned artifact storage plus small tracked reference files.

### 6.3 Implementation interfaces

The starter's logical handoffs are retained:

```text
SeriesRetriever.retrieve(text, top_k) → SeriesCandidate[]
ClaimGrounder.ground(text, candidates) → ClaimSpec
ObservationClient.observations(claim) → Observation[]   # fetched from FRED at analysis time (D14)
QuantitativeVerifier.verify(claim, evidence) → ClaimResult
```

Martin supplies retrieval and the analysis-time observation client. Harel supplies grounding and inference loading. The verifier/API lead is confirmed through D01. Pam makes dependencies reachable and version-consistent at runtime. Retrieval is served by the RAG API (`services/rag_api`, `POST /search`), which the API calls over HTTP; the other interfaces are in-process.

The initial synchronous endpoint may be used while inputs and latency are bounded. A queue/job API is a later architecture decision triggered by measured demand, not a prerequisite invented for MS2.

### 6.4 HTTP behavior

| Endpoint/outcome | Required behavior |
|---|---|
| `GET /api/v1/health` | Process liveness; not a guarantee of available evidence. |
| `GET /api/v1/ready` | Real-analysis readiness and a reason when false. Starter behavior is deliberately 503. |
| `POST /api/v1/analyze` | Validated request to versioned response; only implemented modes are accepted. |
| `/docs`, `/openapi.json` | Developer schema exposure in the adopted FastAPI setup; deployment access policy is explicit. |
| 200 | Successful analysis, including a semantic abstention with reasons. |
| 422 | Invalid request shape or validation failure. |
| 501 | Unimplemented scaffold capability; not used to disguise missing evidence as a result. |
| 503 | Required runtime dependency unavailable/incompatible or selected real mode not ready. |

A later partial-discussion API must specify per-claim failure semantics before adoption. MS2 need not invent asynchronous states just because the final product may need them.

### 6.5 Claim eligibility and verdict matrix

| Eligibility | Verdict | Meaning |
|---|---|---|
| `in_scope` | `SUPPORTED` | Approved interpretation and complete, comparable observations satisfy the predicate. |
| `in_scope` | `REFUTED` | The same quality conditions hold and the predicate is false. |
| `in_scope` | `INSUFFICIENT_EVIDENCE` | The implemented method cannot establish a result from the available evidence. |
| `ambiguous` | `INSUFFICIENT_EVIDENCE` or null | Essential interpretation unresolved; show clarification/reasons. Freeze one consistent behavior before clients depend on it. |
| `out_of_scope` | null | The source/method/claim type is unsupported. |
| `not_verifiable` | null | Opinion or non-factual assertion; not a “false” claim. |

Suggested reason codes include `UNRESOLVED_METRIC`, `UNRESOLVED_PERIOD`, `UNRESOLVED_AGGREGATION`, `MISSING_OBSERVATIONS`, `INCOMPLETE_PERIOD`, `UNIT_MISMATCH`, `UNSUPPORTED_TRANSFORM`, `ZERO_BASELINE`, `NEGATIVE_BASELINE_UNSUPPORTED`, `CAUSAL_METHOD_REQUIRED`, and `OUTSIDE_CATALOG`. Their actual enum/schema version must be approved before public clients rely on them.

<a id="semantics"></a>
## 7. Quantitative verification semantics

### 7.1 Preconditions

Before a verdict, all required semantic fields must be resolved and observations must match the accepted series, population/geography, period, units, transformation, and seasonal adjustment, and come from a single analysis-time retrieval. API access to a number does not establish that it is the correct number for the claim.

The initial catalog shall explicitly declare operations and aggregation allowed per indicator. Do not sum a stock series, average unlike periods without a policy, or treat a price-index level as an inflation rate. A missing or suppressed observation is not zero.

### 7.2 Initial predicate set

Start with two exact, named observation periods and a compatible pair of values, `a` and `b`:

```text
higher / increased: b > a
lower / decreased: b < a
unchanged / exact equality: b = a, where exactness is actually claimed
```

Two endpoint observations establish an endpoint comparison, not monotonic movement throughout an interval. “Increased every month” requires every intermediate observation and a separately supported predicate.

### 7.3 Extensions with explicit activation gates

**Absolute change:** `b − a`, expressed in the series' units. For percentage-valued rates this difference is in percentage points when that is the claimed measure.

**Relative percentage change:** `100 × (b − a) / a`. The baseline `a` must be positive under the initial approved policy. Zero or negative baselines are rejected/abstained unless a domain-specific policy has been reviewed. Never silently replace the denominator with `abs(a)`.

**Rounded statements:** a claimed rounded value may be compared using a tolerance derived from the claim's displayed precision and an approved rule. Do not select an arbitrary tolerance after observing whether it makes a claim pass. Preserve unrounded inputs and round for display separately.

**Annual mean:** activate only for eligible series with complete, comparable constituent periods and an explicit average policy. An annual average differs from December-to-December; a partial current year is not a complete annual mean. Sampling uncertainty is not eliminated by exact arithmetic.

**Derived inflation:** not a default synonym for a price index. Supporting a change in the inflation rate requires an explicit derived measure, enough historical values, and tests; otherwise return an unsupported-transform/clarification result.

No extension becomes active simply because `ClaimSpec.operator` can represent it. The catalog, parser, verifier, training generator, and tests must all support it.

### 7.4 Fixture versus real evidence

For illustration only, if a fictional index is 100 in May and 110 in June, “June was higher than May” is supported and “it fell” is refuted. A 10% relative increase can be computed only when that operator is enabled. These are **synthetic test values**, not FRED observations.

A real demonstration must independently acquire source records and show their IDs/hashes. Never swap those synthetic values into a production-looking series identifier.

### 7.5 Explanation fidelity

A quantitative explanation shall be rendered from the accepted claim, evidence IDs, and executed calculation. A generated sentence that cites the right URL but claims a different value or period fails fidelity. Attention weights and retrieval scores are not evidence of causal explanation.

<a id="model"></a>
## 8. Model and evaluation requirements

### 8.1 Model progression

The proposed MS2 trained baseline is a supervised indicator-selection component, for example fixed text embeddings with a trained linear classifier, combined with explicit date/operator parsing rules. This is a **baseline implementation of part of grounding**, not the final multi-task model. The exact embedding/model choice remains an experiment/configuration decision.

Compare it with an untrained metadata-retrieval baseline on the same catalog and evaluation examples. Later work may fine-tune a transformer for structured parsing, train a retriever/reranker, or learn evidence aggregation. A more complex architecture must earn its place through the evaluation report.

### 8.2 Supervision and label integrity

| ID | Phase | Requirement and observable acceptance condition |
|---|---|---|
| REQ-ML-001 | M2-T | Each generated example shall retain the observation values it was generated from with their retrieval time (D14), logical claim, expected series, temporal/operator fields, generator/template version, and provenance family ID. |
| REQ-ML-002 | M2-T | Every perturbed claim shall be re-executed/reviewed before labeling. Changing a date, geography, number, or operator shall not automatically label it refuted. |
| REQ-ML-003 | M2-T | Paraphrases, mutations, and examples from the same base observation/logical family shall remain in the same dataset split. Use grouped splits and document overlap checks. |
| REQ-ML-004 | M2-T | Synthetic, team-authored realistic, and naturally sourced examples shall have separate origin labels and separately reported metrics. |
| REQ-ML-005 | M2-T | The team shall prepare a small independently reviewed evaluation set. A planning target is 30–50 natural claims; shortages shall be reported rather than filled with relabeled synthetic examples. |
| REQ-ML-006 | M2-T | Evaluation thresholds and model selection shall use development data. Held-out test results shall not be repeatedly optimized against; reused test data must be redesignated as development data. |
| REQ-ML-007 | M2-T | Model artifacts shall include preprocessing/embedding revision, label map, training commit, split/data hashes, hyperparameters, seed, compatibility information, measured metrics, and loading instructions. |
| REQ-ML-008 | M2-T | Reports shall include retrieval/model and end-to-end errors, abstention coverage, counts, and known limitations. Unmeasured values shall be written as unmeasured, not estimated successes. |
| REQ-ML-009 | FUT | Any probability displayed as confidence shall have a stated target and calibration evaluation. Normalizing scores, multiplying slot confidences, or taking their geometric mean shall not by itself justify a calibrated probability. |

A frozen final evaluation set and a smaller development set are preferred. With limited examples, report raw counts and uncertainty; do not imply that a tiny natural sample establishes broad-domain reliability.

### 8.3 Evaluation measures

Report retrieval top-1/top-K indicator accuracy and mean reciprocal rank; trained indicator accuracy and macro-F1; slot/exact logical-form accuracy where applicable; supported/refuted/abstention outcomes; and whether the correct observations and computation were used.

For one correct indicator per query, `Recall@K = mean(1[gold indicator in top K])`. If multiple indicator choices are acceptable, annotate that set and define the scoring rule. `MRR` uses the first acceptable item's rank, zero if none is retrieved.

For end-to-end evaluation, report both **coverage** (fraction receiving a decided factual verdict) and **error among decided claims**. A model that abstains on everything does not have useful coverage; a model that guesses on everything does not have justified reliability. Report performance separately on synthetic, natural, and ambiguous/out-of-scope inputs.

A training curve or model score is not proof that the UI, data pipeline, or Compose deployment works. Conversely, a successful pipeline run is not proof of generalization.

<a id="nonfunctional"></a>
## 9. Non-functional requirements

| ID | Phase | Requirement and acceptance evidence |
|---|---|---|
| REQ-NFR-001 | M2-C | Reproducibility: another member shall run the documented selected mode from a clean checkout and obtain the same source IDs and deterministic calculations from the same artifacts. Hardware-related ML reproducibility limits shall be disclosed. |
| REQ-NFR-002 | M2-C | Security: keys shall remain server-side and absent from git, container layers, browser bundles, and exported logs; test with dummy sentinel secrets and inspect outputs. |
| REQ-NFR-003 | M2-C | Input isolation: text/metadata shall be treated as data, not executable instructions. No arbitrary URL fetching, SQL, shell execution, or user-selected filesystem writes. |
| REQ-NFR-004 | M2-C | Privacy: submission text shall not be retained in analytics/logs by default. Debug retention must be explicit and limited; shared examples must be sanitized and permission-reviewed. |
| REQ-NFR-005 | M2-C | Reliability: provider/model/index failures shall produce bounded, explainable failures; no hidden fixture fallback. A failed ingestion run shall not report success. |
| REQ-NFR-006 | M2-C | Observability: runs shall record stage durations, selected versions, outcome and reason, with identifiable but non-sensitive run IDs. |
| REQ-NFR-007 | M2-C | Maintainability: source acquisition, grounding, observation lookup, verification, and rendering shall be separately testable behind agreed interfaces. |
| REQ-NFR-008 | M2-C | Usability: main text input, analysis action, results, and errors shall be keyboard-usable; factual statuses shall not rely on color alone. |
| REQ-NFR-009 | M2-C | Performance: measure index-build, cold-start, warm-query, and full-analysis timing on the documented machine. Approve limits before load testing; no invented production latency/SLA claim. |
| REQ-NFR-010 | M2-C | Resource control: input length, retrieval K, provider retries, and processing time shall be bounded by documented configuration. Report test concurrency rather than promising unspecified scale. |
| REQ-NFR-011 | FUT | Public deployment shall be gated by access control, retention/deletion policy, provider terms/attribution, secrets review, abuse controls, monitoring, and rollback. A local demo is not automatically public-ready. |
| REQ-NFR-012 | FUT | Bias evaluation shall distinguish retrieval completeness, omission of qualifying evidence, narrative symmetry, and human outcomes. Merely running two agents shall not be reported as proof of reduced confirmation bias. |

Docker Compose supports health and successful-completion dependency conditions; Pam must implement and test the actual readiness path. [T2] No specific Docker image tags, resource sizing, or package versions are certified by this SRS.

<a id="acceptance"></a>
## 10. Acceptance and traceability

### 10.1 Acceptance scenarios

| Test ID | Scenario | Pass condition | Key requirements |
|---|---|---|---|
| AT-01 | Identity and repo adoption | New branding/Pam paths correct; historic references identified; no broken imports introduced by a blind rename. | REQ-ID-001–004 |
| AT-02 | Clean environment/start | Second member runs documented command with declared prerequisites; health/readiness and one-shot jobs behave correctly. | REQ-OPS-001–004, REQ-NFR-001 |
| AT-03 | Real metadata acquisition and observation fetch | A real ingestion run fills the Chroma index from FRED metadata with no secrets stored; a repeat run updates records in place without duplicates. An analysis fetches observations from FRED with retrieval time and realtime range recorded; no observation values are stored locally. | REQ-DAT-001–007 |
| AT-04 | Actual vector retrieval | Query retrieves context from the built Chroma collection; metadata, version, and score type are saved. | REQ-RET-001–004 |
| AT-05 | Grounding and model loading | Model artifact loads outside notebooks; golden text/candidates produce correct spec or unresolved fields; preprocessing matches training. | REQ-GRD-001–003, REQ-ML-007 |
| AT-06 | Supported comparison | Approved real claim uses correct observations; displayed formula satisfies predicate; every input ID resolves. | REQ-VER-001–002, REQ-UI-002 |
| AT-07 | Refuted comparison | Same approved evidence evaluates a false predicate; no desired verdict influences retrieval. | REQ-VER-001–004 |
| AT-08 | Semantic abstention | Missing/ambiguous/incompatible evidence produces a reasoned non-decision, not a guess. | REQ-IN-003–004, REQ-VER-003–005 |
| AT-09 | Operational failure | Missing key/index/model, failed provider, and unimplemented capability produce distinct error/readiness behavior. | REQ-API-002–003, REQ-NFR-005 |
| AT-10 | Unit/time arithmetic | Fixtures cover period order, monthly/annual ambiguity, missing periods, percentage points, relative change, rounding, zero/negative baseline. Disabled operations abstain. | REQ-VER-004, section 7 |
| AT-11 | Version mismatch | Incompatible index/model fails; synthetic evidence cannot pass as real; calculation cannot cite missing observations. | REQ-VER-006, REQ-RET-004 |
| AT-12 | UI/API demonstration | New frontend sends actual request and exposes loading/error/result/provenance; fixture indicator is unavoidable. | REQ-API-004, REQ-UI-001–004 |
| AT-13 | Training and evaluation | Reproducible baseline run with grouped splits, origin labels, artifact, metrics/counts, and error examples. | REQ-ML-001–008, REQ-OPS-007 |
| AT-14 | Safety and input boundaries | Blank/oversized inputs fail; opinion/causal inputs do not acquire arbitrary factual verdicts; secret sentinel absent from export. | REQ-IN-001–004, REQ-NFR-002–004 |
| AT-15 | Submission rehearsal | Branch/full hash matches saved versions; logs/screenshots/slides exist; all three members explain another component. | REQ-OPS-005–008 |
| AT-F01 | Later shared-evidence agents | Both agents reference the same package; invalid citations fail; valid calculations survive narrative errors. | REQ-AGT-001–006 |

Tests AT-10's optional operators pass by correct execution **or explicit unsupported behavior**, according to the approved scope. Do not expand scope just to satisfy a fixture that was intended as a safety test.

### 10.2 MS2 release gates

**Course-aligned foundation:** environments, containers, acquisition/preprocessing, data/version tracking, real metadata→embedding→Chroma retrieval, actual UI/backend interaction, run evidence, documentation, and presentation readiness.

**Team's bounded vertical slice:** trained baseline with honest evaluation; one supported and one refuted real-data example; one justified abstention; correct artifact/version handoffs; integrated evidence/calculation display. These extend the foundation without importing all future features into MS2.

**Release discipline:** no secrets, no synthetic-as-real substitution, no misleading readiness, no unexplained failed tests. Any scope reduction must be recorded and discussed with Javier when it changes an assessed expectation. Performance targets not yet approved cannot be retroactively reported as achieved.

### 10.3 Requirement-to-work-package map

| Work package | Tracker IDs | Requirement families |
|---|---|---|
| Repository and contracts | MS2-001–004 | ID, API contract portion |
| Environment/infrastructure | MS2-005–008 | OPS, NFR reproducibility/security |
| Data and retrieval | MS2-009–013 | DAT, RET |
| Model and evaluation | MS2-014–018 | GRD, ML |
| Orchestration/verifier | MS2-019–020 | VER, API |
| Frontend and integration | MS2-021–023 | UI, API, EVD |
| Acceptance/security | MS2-024–025 | NFR, acceptance scenarios |
| Delivery and shared understanding | MS2-026–030 | OPS, ID lifecycle |
| Optional short discussions | MS2-031 | IN-005 |
| Later product work | FUT-001–008 | FUT requirements |

<a id="change"></a>
## 11. Change control and source basis

### 11.1 Authority

The user's latest corrections settle the team name **Pam**, product **The Antagonist**, and one repository across all milestones. Earlier filenames and scaffold identifiers do not override those decisions. Team-assigned high-level workstreams are confirmed; detailed implementation allocations and numerical thresholds remain proposed until recorded as approved.

Course deliverables come from the supplied MS2 screenshots. The official page was checked on October 4, 2026 for consistency. Local framework, operator, artifact, and review choices are this project's design—not course-mandated technologies unless explicitly stated.

### 11.2 Change procedure

A change proposal identifies the requirement, motivation, producer/consumer impact, test change, owner, and delivery phase. Approved changes update the SRS version and tracker decision log. Contract-breaking changes include schema migration. Deferred requirements remain visible with a phase label rather than silently disappearing or appearing as implemented.

### 11.3 References

- **[C1] Course basis:** user-supplied MS2 screenshots; external corroboration: [AC215 Milestone 2](https://harvard-iacs.github.io/2026-AC215/milestone2/). Submission/presentation logistics are summarized in the README; current announcements take precedence over this dated planning document.
- **[P1] Existing artifact basis:** supplied `Evidence_Forum_MS2_Starter.zip`, especially `packages/contracts/`, `services/api/`, `ml/`, `services/pipeline/`, and its validation report; plus `Evidence_Forum_MS2_Repository_Guide.md`. Inspected for structure/behavior definitions; this document does not independently certify all runtime tests.
- **[F1]** [FRED series metadata](https://fred.stlouisfed.org/docs/api/fred/series.html).
- **[F2]** [FRED observations](https://fred.stlouisfed.org/docs/api/fred/series_observations.html).
- **[F3]** [FRED API terms](https://fred.stlouisfed.org/docs/api/terms_of_use.html). Review source-specific use and distribution conditions before sharing data.
- **[T1]** [Chroma client/server documentation](https://docs.trychroma.com/docs/run-chroma/client-server).
- **[T2]** [Docker Compose startup and dependency conditions](https://docs.docker.com/compose/how-tos/startup-order/).
- **[T3]** [uv locking and synchronization](https://docs.astral.sh/uv/concepts/projects/sync/).

External references were checked October 4, 2026. This specification does not claim new data acquisition, model training, provider permissions, a live GitHub repository, or measured mitigation of confirmation bias.
