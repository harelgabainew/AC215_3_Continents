# The Antagonist — Software Requirements Specification

**November 12 reconciliation:** Firebase sign-in/Hosting, Cloud Run services,
Chroma VM/ingestion, Cloud Logging and the Vertex ERE bundle pipeline are
implemented, with [November 11 deployment evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md).
The [Vertex/W&B experiment](../experiments/pam/reranker-vertex-ai/README.md) records
six completed MiniLM training runs. The cloud reranker is disabled; forecasting
evaluation, model promotion and complete operational acceptance remain open.

**Implementation update, November 6:** one person's argument uses Jev extraction,
per-claim FRED verification and separate factual gates in contract 0.10.0.
Compatible passed gates can receive optional frozen ERE predictor-selection
context. This is an in-sample diagnostic; causal inference, evaluated forecasting
remain unfinished. The later cloud slice is recorded above. See the [current flow](architecture/argument-verification-flow.md);
MS2 requirement history and original acceptance evidence below retain their dates.


**Maintained reconciliation: November 12, 2026.** This page preserves the requirement
IDs from the October 4 MS2 baseline while separating implemented behavior,
unverified acceptance and proposed MS3 work. It is not evidence of new team
approval or implementation. The [complete prior specification](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/SRS.md) preserves
original wording, dated updates, participants and source basis.

| Document field | Value |
|---|---|
| Document ID | ANT-SRS |
| Baseline | Version 1.0, October 4, 2026; historical MS2 planning requirements |
| Maintained view | November 12 reconciliation against code and dated records; no new runtime checks |
| Implemented application | Single-person argument extraction, independent FRED verification, factual gates and optional ERE context, contract 0.10.0; local active MiniLM, cloud mode off; Firebase sign-in/Hosting and cloud services |
| Proposed next phase | [MS3 plan](milestones/ms3/PLAN_ms3_v2.md); Harel-requested draft, not all-team ratification |
| Team | Harel, Pam, Martin |
| Related documents | [Guide](PROJECT_GUIDE.md), [tracker](PROJECT_TRACKER.md), [architecture](architecture/README.md), [setup](../README.md) |

“Shall” remains a requirement, not a completion claim. Code establishes an
implemented path; dated test/run evidence establishes what was checked then.
Course requirements come from the official brief. Project safeguards, model
choices and numerical gates are separate design decisions.

## Contents

1. [Purpose](#purpose)
2. [Scope and phases](#scope)
3. [Actors and ownership](#actors)
4. [Boundaries](#boundaries)
5. [Functional requirements](#functional)
6. [Contracts and interfaces](#contracts)
7. [Verification semantics](#semantics)
8. [Model and evaluation](#model)
9. [Non-functional requirements](#nonfunctional)
10. [Acceptance and traceability](#acceptance)
11. [Change control and sources](#change)

<a id="purpose"></a>
## 1. Purpose and product definition

Antagonist checks explicit economic propositions against inspectable evidence.
The current application accepts one person’s argument. Jev extracts statements,
context and asserted links, then interprets each eligible claim against retrieved
FRED candidates. A typed compiler validates meaning before exact observations and
deterministic calculations produce individual factual results. MiniLM reorders
candidates; neither it nor Jev determines truth.

Argument extraction, independent subclaim checks and a narrow ERE context path
are implemented. The remaining MS3 work includes broader validated statistical
coverage, held-out forecasting and uncertainty evaluation, and a faithful generated
explanation. Two true historical statements do not establish a causal
link. Optional debate agents are distinct from required proposed explanation.
Human confirmation-bias reduction remains an unmeasured research hypothesis.

<a id="scope"></a>
## 2. Scope and delivery phases

### 2.1 Requirement phase labels

Original phases remain attached to stable IDs: **M2-C** course-supporting project
requirements, **M2-T** additional team commitments, **M2-S** optional MS2 work and
**FUT** deferred product work. They describe the original delivery baseline;
a FUT or M2-S label alone does not override the new MS3 draft's priorities.

### 2.2 Implemented MS2 foundation

The catalog has 1,000 metadata records; reviewed phrase/operation coverage is
bounded separately. Exact dates, approved changes/comparisons/thresholds,
selected cross-series operations and complete annual means are supported under
versioned rules. Contract 0.8 adds typed `verification_check`. An unresolved
interpretation is not a false claim. Numerical histories are fetched on demand,
not stored in Chroma. A pinned metadata file and DVC index backup do exist.

Discussion requests still return 501. Screenshots/discussions in the browser are
explicit demos. Forecasting, generated explanation, persistent profiles/discussion
history and live debate are not implemented. Firebase sign-in/allowlisting,
cloud ERE serving and a Vertex snapshot/selection/validation pipeline are
implemented separately. Jev argument extraction and factual gates are
implemented within `single_claim`, independently of the discussion endpoint.
The optional ERE service attaches a frozen report only for an explicit
adjacent-month CPIAUCSL percentage-change premise and a UNRATE level-comparison
conclusion, with both facts supported. Ordinary year-over-year inflation is not
that metric. See the [integration record](milestones/ms3/evidence/ere-stage3-2026-11-06/README.md).

### 2.3 Proposed MS3 scope

[The draft](milestones/ms3/PLAN_ms3_v2.md) requires argument extraction first in
the product dependency order, independent historical checks, bounded inference,
ERE eligibility/forecasting/predictive-information evidence and faithful
explanation. Catalog-wide routing includes explicit unsupported cases; it does
not promise validated models for every series/pair. The monthly CPI-growth pilot
is implemented; forecasting methods, broader profiles and evaluation gates still
require research and review. The draft separately maps tracked serverless
training, an automated workflow, a staff-accessible model/API and monitoring to
the course brief. Deployed services, the ERE bundle workflow and logging have
dated evidence. Six separate tracked Vertex/W&B MiniLM training runs are recorded;
dashboards/alerts, model promotion, held-out evaluation
and complete acceptance remain open.

### 2.4 Deferred scope

Debate agents are optional after required MS3 integration. Full ASPIC+ reasoning,
universal causal identification, OCR, new providers, persistent profiles, public commenting
and automatic retraining are outside the proposed minimum. Preserve these ideas
without making their placeholder directories imply implementation.

<a id="actors"></a>
## 3. Actors and ownership

Readers submit text and inspect/correct interpretation; they cannot alter source
observations. Evaluators need documented executable interfaces and evidence.
Agents, when implemented, consume bounded evidence and cannot grant themselves
new tools or rewrite calculations.

[D01](decisions/D01-api-verifier-ownership.md) and the pinned prior SRS retain the
original MS2 allocations and pending confirmation. Harel's MS3 direction assigns
**Pam cloud deployment** and **Harel/Martin shared remaining work**. Task leads,
capacity and review handoffs remain to be recorded; this is not sign-off on behalf
of either teammate. [The plan](milestones/ms3/PLAN_ms3_v2.md#12-work-packages-and-concrete-acceptance)
defines the proposed code/cloud boundary.

<a id="boundaries"></a>
## 4. System boundaries and terminology

### 4.1 Logical components

Current Compose runs web, analysis API, RAG and a separate Chroma server. A
one-off ingestion job reads the committed catalog; metadata refresh is a separate
command. RAG/ingestion connect through `CHROMA_URL`; embedded mode is available
when unset. Training is an explicit separate job. Contracts are a dependency,
not a service. An optional internal `ere` service mounts a verified selection
bundle read-only; it neither refits nor fetches provider data on requests.
Cloud deployment additionally uses Firebase Hosting/sign-in, Cloud Run
API/RAG/ERE, a Chroma VM, an ingestion job and GCS ERE bundles.
See [current architecture](architecture/current-technical-architecture.md).

### 4.2 Important distinctions

| Term | Meaning |
|---|---|
| Grounding | Accepted metric/date/unit/operation interpretation, separate from retrieval ranking |
| Evidence | Validated observations, metadata, calculations and provenance; not model prose |
| Snapshot | An explicitly versioned artifact; the existing DVC snapshot is a metadata index, not every FRED history |
| Vintage | Provider historical information state; retrieval time alone does not reconstruct it |
| Abstention | Method/interpretation/evidence cannot justify a factual decision |
| Operational failure | Missing/unavailable/incompatible dependency, not a truth verdict |
| Recorded run | Dated saved output; never silently substituted for fresh observed evidence. A served frozen ERE report is explicitly identified as context. |
| Evidence graph | Typed links between records; no graph database or neural graph model is implied |
| Natural claim | Attributable source material with recorded context; synthetic/team-authored text remains labeled as such |

### 4.3 Trust boundaries

User text and metadata are data, not executable instructions. Interpretations
must pass semantic checks before calculation. Browser consumers receive no
provider credentials or direct Chroma writes. Future generated explanations must
preserve evidence identity, numerical values and the limits of inference.

<a id="functional"></a>
## 5. Functional requirements

The tables retain original IDs/phases. Reconciled storage/runtime wording records
D16/D19/D22 and actual implementation boundaries; it does not certify all
acceptance conditions. [The pinned baseline](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/SRS.md) retains superseded text.

### 5.1 Identity, documentation, and lifecycle

| ID | Original phase | Requirement / reconciled interpretation |
|---|---|---|
| REQ-ID-001 | M2-C | New product-facing documentation and UI shall use **The Antagonist**, the repository shall be named `the-antagonist`, and team references shall use **Pam**. Historic artifacts can preserve their original names with an archive note. |
| REQ-ID-002 | M2-C | The repository shall support all milestones. A reviewed `main` integration history and milestone submission branches/artifact records shall preserve prior submissions without requiring a new repo per milestone. |
| REQ-ID-003 | M2-C | README, SRS, project guide, and tracker shall distinguish implemented, fixture-only, planned, and deferred behavior. A claim of completion shall link to implementation/test evidence. |
| REQ-ID-004 | M2-C | Personal experiment folders shall be `experiments/harel/`, `experiments/pam/`, and `experiments/martin/`. Runtime services shall not import from them. |

### 5.2 Inputs and claim handling

| ID | Original phase | Requirement / reconciled interpretation |
|---|---|---|
| REQ-IN-001 | M2-C | The API shall accept nonempty English text as one person’s argument in `single_claim` mode, with an explicit input type; the initial adopted contract limit is 8,000 characters. Blank/oversized/invalid payloads shall fail validation. |
| REQ-IN-002 | M2-T | Processing shall preserve the submitted wording separately from its normalized interpretation, so the user can see what was actually checked. |
| REQ-IN-003 | M2-T | Relative dates or underspecified temporal comparisons shall be resolved only using an explicit, recorded reference/aggregation policy; otherwise the result shall request clarification or abstain. |
| REQ-IN-004 | M2-T | The system shall distinguish `in_scope`, `ambiguous`, `out_of_scope`, and `not_verifiable`. Unsupported causal inference or an opinion shall not be mislabeled as a factual refutation. |
| REQ-IN-005 | M2-S | The original short-discussion requirement sought bounded atomic claims with source-text spans and a visible extraction limit. The implemented MS3 slice applies that structure to one person’s argument in Single claim mode; multi-speaker discussion remains unimplemented. It shall not claim that sentence splitting alone guarantees complete atomic-claim extraction. |
| REQ-IN-006 | FUT | Screenshot input shall preserve extracted text, uncertainty, and user corrections before verification; a screenshot containing text shall not be presented as image-authenticity analysis. |

### 5.3 Data acquisition and storage

| ID | Original phase | Requirement / reconciled interpretation |
|---|---|---|
| REQ-DAT-001 | M2-C | The ingestion pipeline shall use a reviewed FRED catalog with series identifiers, definitions, provider identity, frequency, units, seasonal adjustment, and allowed verification operations. An unreviewed candidate catalog shall remain labeled as such. |
| REQ-DAT-002 | M2-C | Ingestion reads a committed, versioned metadata catalog, cleans/chunks it and writes metadata/vectors to Chroma. This does not populate numerical observation histories. D16/D19 supersede the original no-files/no-manifests restriction. |
| REQ-DAT-003 | M2-C | Catalog, encoder revision and chunk/document policy shall identify the index. Current collection identity incorporates these fingerprints; source code and run records provide additional provenance. Secrets shall not be stored or logged. |
| REQ-DAT-004 | M2-C | Ingestion shall reuse complete expected chunk sets and rebuild incomplete series without duplicates. Versioned collections preserve earlier identities; DVC provides a separate restorable index snapshot. This supersedes the original in-place-only/no-retained-state assumption. |
| REQ-DAT-005 | M2-C | Live historical claim observations shall come from FRED with exact series/date, decimal/null value, units, provider, acquisition time and realtime interval. Missing stays missing. Current historical first-release claims remain unsupported; the separate ERE pilot snapshot has its own explicit acquisition/vintage policy. |
| REQ-DAT-006 | M2-C | The pipeline and the analysis-time observation client shall fail clearly on missing credentials, malformed responses, unavailable provider, or incompatible data. Retries shall be bounded and logged; a failed ingestion run shall fail visibly rather than report success, and a failed observation fetch is an operational failure, not a verdict. |
| REQ-DAT-007 | M2-C | Data distribution decisions shall record source-use/attribution review. The existence of a FRED API endpoint shall not be treated as permission to redistribute every underlying series. |
| REQ-DAT-008 | FUT | Additional providers shall integrate through versioned adapters and documented unit, geography, period, population, revision, and provenance mappings. Multiple hosts of the same underlying observations shall not count as independent corroboration. |

### 5.4 Retrieval and grounding

| ID | Original phase | Requirement / reconciled interpretation |
|---|---|---|
| REQ-RET-001 | M2-C | The pipeline shall create metadata documents/chunks using a documented policy. Each chunk shall retain its series identity, definition, unit, and frequency context. |
| REQ-RET-002 | M2-C | Documents shall be embedded using pinned compatible settings into a persistent versioned Chroma collection. The committed catalog, chunk policy and DVC backup manifest are distinct artifacts; the former no-manifest wording is superseded. |
| REQ-RET-003 | M2-C | A query shall retrieve top-K candidate contexts from the real built index, returning scores with their score type and provenance. Save at least one actual query→context artifact and its logs. |
| REQ-RET-004 | M2-C | Query embeddings and stored document embeddings shall use compatible revisions and dimensions. An incompatible required index/catalog combination shall fail readiness or analysis. Optional reranker failure may preserve retrieval only with explicit fallback provenance; it must not pretend model inference succeeded. |
| REQ-RET-005 | M2-T | Candidate acceptance shall consider semantic compatibility, not rank alone. Similar words shall not override incompatible units, populations, geographic coverage, or time definitions. |
| REQ-GRD-001 | M2-T | Grounding shall produce a versioned `ClaimSpec` (currently Jev selections plus typed compilation) containing the accepted indicator or unresolved fields, periods, operator, aggregation, and claimed quantity where relevant. |
| REQ-GRD-002 | M2-T | The project shall supply a reproducibly trained grounding-related baseline, artifact, evaluation and loader. The implemented MiniLM reranker is that trained runtime component; Jev extraction and deterministic validation remain separate. Frozen embedding retrieval alone is not custom training. |
| REQ-GRD-003 | M2-T | The API shall call the inference interface rather than a training notebook. Provider/model use, deterministic validation and fixture behavior shall be distinguishable in run metadata/UI disclosures. The retired regex grounder is not a fallback. |
| REQ-GRD-004 | FUT | Multi-task parsing/retrieval and claim–evidence aggregation shall be introduced through documented experiments and versioned contracts, not by changing the meaning of existing confidence or label fields silently. |

### 5.5 Numerical verification and abstention

| ID | Original phase | Requirement / reconciled interpretation |
|---|---|---|
| REQ-VER-001 | M2-T | Accepted claims shall fetch exact observations from FRED by indicator and period at analysis time; approximate text retrieval shall not invent or interpolate factual values. |
| REQ-VER-002 | M2-T | Every `SUPPORTED` or `REFUTED` quantitative result shall include eligible evidence and a deterministic calculation whose input IDs all exist in the displayed evidence. |
| REQ-VER-003 | M2-T | Missing values, ambiguous aggregation, unsupported transforms, incomplete required periods, incompatible units, and unsupported zero/negative-baseline operations shall cause clarification or `INSUFFICIENT_EVIDENCE`, with a reason code. |
| REQ-VER-004 | M2-T | The verifier shall apply the approved arithmetic policies in section 7. Changing a policy shall version the verifier and regenerate affected labels/tests. |
| REQ-VER-005 | M2-T | The result shall distinguish factual evidence insufficiency from an unavailable service or unimplemented pipeline; technical failures shall not become `REFUTED` results. |
| REQ-VER-006 | M2-T | Metadata/catalog compatibility shall be checked and each quantitative verification shall use a consistent acquisition/realtime interval. Contract 0.10 retains exact evidence provenance; the argument pipeline pins a shared current vintage, dated in FRED's time zone (America/Chicago), with bounded per-analysis acquisition. |
| REQ-VER-007 | FUT | `CONFLICTING` evidence shall be a separate, defined state introduced in a contract update. Different periods/definitions, missing evidence, or one true and one false claim shall not automatically produce this state. |

### 5.6 API and frontend

| ID | Original phase | Requirement / reconciled interpretation |
|---|---|---|
| REQ-API-001 | M2-C | The API shall expose input/output schemas and a bounded analysis endpoint. JSON examples and generated schema shall agree with executable contract definitions. |
| REQ-API-002 | M2-C | Liveness shall report process health; readiness shall check required runtime resources. A running fixture/API process alone shall not report readiness for real analysis. |
| REQ-API-003 | M2-C | Errors shall contain an actionable code/message. Invalid shape, unavailable infrastructure, unimplemented features, and successful semantic abstention shall remain distinguishable. |
| REQ-API-004 | M2-C | The UI and API shall exchange actual requests/responses. A new frontend shell alone, with no backend interaction, shall not constitute the submitted app skeleton. |
| REQ-UI-001 | M2-C | The repository shall contain the canonical UI and actual backend integration. The implemented review workspace preserves the intended experience while keeping browser demos distinct from real analysis. |
| REQ-UI-002 | M2-T | A result shall display submitted claim, interpreted metric/period/aggregation, evidence values/units, calculation, status/reason, source, observation retrieval time, and model mode. |
| REQ-UI-003 | M2-C | The UI shall expose empty/loading/error/unsupported states and clearly distinguish `fixture`, `live` (real FRED observations at analysis time), and recorded runs. Fixture mode shall be visibly synthetic. |
| REQ-UI-004 | M2-C | Unimplemented screenshots, discussion features, or agents shall not have controls that appear to perform a real analysis. |
| REQ-UI-005 | FUT | The discussion interface shall link claim mentions, evidence, opposing cases, and synthesis; users shall be able to inspect evidence without accepting an agent's prose. |

### 5.7 Evidence records and future agents

| ID | Original phase | Requirement / reconciled interpretation |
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

| ID | Original phase | Requirement / reconciled interpretation |
|---|---|---|
| REQ-OPS-001 | M2-C | Each Python environment shall have its own manifest/lock workflow and the frontend its native manifest/lock. Current environments are per component; there is no root Python project/lock. Pam leads proposed cloud deployment, with executable code supplied by component owners. |
| REQ-OPS-002 | M2-C | Deployable components shall have Docker build instructions and a composed start-to-finish workflow invoked by one documented root command after stated prerequisites. |
| REQ-OPS-003 | M2-C | Startup shall distinguish process health, index readiness and successful one-off jobs. Current Compose gates Chroma health, ingestion completion, RAG readiness and API liveness; the separate analysis readiness endpoint performs the live FRED check. |
| REQ-OPS-004 | M2-C | Index/model persistence, paths, ports, environment variables (including the runtime `FRED_API_KEY`) shall be documented and tested on another teammate's clean checkout. |
| REQ-OPS-005 | M2-C | Logs and evidence artifacts shall record input→output, code commit, index/model/verifier versions, observation retrieval times, and actual commands; secrets and unnecessary user text shall be excluded. |
| REQ-OPS-006 | M2-C | The milestone evidence package shall include setup/run instructions, instance screenshot, pipeline logs, a retrieval example, app/backend demonstration, slides, and submission commit identification. |
| REQ-OPS-007 | M2-T | Training/evaluation shall be a repeatable documented job with run metadata. It shall not execute automatically on every app startup or HTTP request. |
| REQ-OPS-008 | M2-C | A second team member shall demonstrate or explain each major component. Review evidence shall be recorded before submission rehearsal. |
| REQ-OPS-009 | FUT | Deployment automation, monitored model promotion/rollback and later infrastructure shall use explicit gates and versioned artifacts. The MS3 draft proposes tracked cloud training, an automated workflow, serverless serving and monitoring; automatic retraining remains outside its required scope. |

Current gaps must remain visible: discussion extraction is not implemented;
`out_of_scope`/`not_verifiable` are contract vocabulary but the quantitative
abstention helper does not consistently emit those classifications. Independent
annotation, source review and clean-machine acceptance need their own evidence.

<a id="contracts"></a>
## 6. Data and interface requirements

### 6.1 Contract authority and migration

Executable definitions are [antagonist_contracts](../packages/contracts/src/antagonist_contracts/models.py),
currently 0.10.0, not the unrecovered `ef_contracts` starter. Update models, JSON
schemas/examples, generated TypeScript, runtime guards and producer/consumer
tests together. [Regeneration instructions](../packages/contracts/README.md)
are authoritative for the current tools.

### 6.2 Existing contract objects

| Object | Current meaning |
|---|---|
| `AnalyzeRequest` | Trimmed text, input type, optional reference date and IANA time zone; accepting `discussion` in schema does not enable it |
| `TimeContext`, `ResolvedPeriod` | Recorded reference clock and explicit resolved intervals |
| `SeriesCandidate` | Metadata/chunk provenance, original score and separate optional reranking provenance |
| `ClaimSpec` | Accepted/unresolved semantic fields; optional typed `verification_check` for compositional readings |
| `Observation` | Decimal/null value, source metadata, acquisition time and FRED realtime interval |
| `Calculation` | Operation, exact evidence references, result/unit and interpretation |
| `ClaimResult` | Interpretation, eligibility/verdict, evidence and explanation; deterministic authority |
| `AnalysisResponse` | One-person argument envelope with statement executions, independent claim results and relationship gates; `model_version` is applied reranker identity or null |
| `Argument`, `StatementExecution`, `RelationshipAssessment` | Source spans/context, claim ownership, factual prerequisites and optional typed ERE request/response; causal relationship assessment remains `not_assessed` |
| `ERERequest`, `EREResponse`, `ERESelectionResult` | Exact profile/metric/window and statement references; frozen in-sample selection result or explicit unsupported/unavailable/error outcome |

Legacy nullable factual snapshot fields remain for fixture compatibility; live
per-claim observation results set them null. ERE results carry their own frozen
`snapshot_id` and do not change factual observation provenance. `SnapshotManifest` is not an active observation-store contract.
The frontend expects 0.10.0 and graph-linked statement/result lists.
`ere-service-1.0` envelopes are embedded in relationship assessments; their
profile/run/snapshot/report identities stay separate from reranker and Jev
provenance. Python and browser validators bind diagnostics to actual factual
checks, supported gates, metrics, windows and IDs. Completed ERE means context
retrieval completed, not that the speaker's causal explanation was established.

### 6.3 Implementation interfaces

```text
SeriesRetriever.retrieve(text, top_k) → SeriesCandidate[]
Jev extract(text, call) → Argument
Jev ground(resolved_text, candidates, context, call) → compiled claim fields
ArgumentPipeline.analyze(text, reference_date, time_zone) → AnalysisResponse
ObservationClient.observations(claim) → Observation[]
QuantitativeVerifier.verify(claim, evidence) → ClaimResult
map_ere_request(analysis_id, link, claims) → ERERequest or unsupported reason
EREClient.analyze(request, deadline, cancel_event) → EREResponse
```

The API performs Jev provider calls, HTTP retrieval and in-process typed
compilation/verification. Reviewed
compositional metric mentions may request supplemental indexed records by exact
ID; ranking does not authorize a new interpretation. The observation client
fetches the check's required dates, not a training history.

### 6.4 HTTP behavior

| Endpoint/outcome | Implemented meaning |
|---|---|
| `/api/v1/health` | Process liveness |
| `/api/v1/ready` | Small real Jev/retrieval/FRED/verification probe; liveness is separate |
| `/api/v1/examples` | Catalog examples; not connected to the canonical UI picker |
| `POST /api/v1/analyze` | One person’s argument in `single_claim` mode; discussion returns501 |
| `/docs`, `/openapi.json` | FastAPI schema interfaces |
| 200 | Analysis result or semantic abstention |
| 422 | Invalid request |
| 501 | Unsupported input capability |
| 503 | Required dependency failure or failed readiness |

Per-claim partial results are implemented: one dependency failure need not discard
another claim's verified evidence. Optional ERE failures also preserve factual
results. All ERE links share a ten-second stage budget within the analysis deadline.

### 6.5 Claim eligibility and verdict matrix

| Eligibility/result | Current meaning |
|---|---|
| `in_scope` + `SUPPORTED` / `REFUTED` | Valid evidence satisfies / fails the approved predicate |
| `in_scope` + `INSUFFICIENT_EVIDENCE` | Complete interpretation but inadequate evidence/method |
| `ambiguous` + null | Unresolved interpretation; show clarification/reasons |
| `out_of_scope`, `not_verifiable` | Supported by contract/UI vocabulary; raw-language classification remains incomplete |

Use actual emitted reason codes from implementation. Do not invent an enum or
convert an operational failure into semantic insufficiency.

<a id="semantics"></a>
## 7. Quantitative verification semantics

### 7.1 Preconditions

Validate metric/units/geography, periods, transformations, complete evidence,
unique identities and common acquisition/realtime provenance before arithmetic.
A retrieved candidate is not proof of correct interpretation. Never replace
missing values with zero or silently substitute nearby dates.

### 7.2 Initial predicate set

The legacy direction predicates compare exact dated values: `b>a`, `b<a`, or
`b=a`. Endpoints do not establish monotonic movement throughout the interval.

### 7.3 Extensions with explicit activation gates

Current reviewed rules include absolute/relative change, monthly year-over-year,
complete annual means for UNRATE/PAYEMS/CPIAUCSL, thresholds and bounded
cross-series/compositional comparisons. Relative percentage changes need a
positive baseline; percentage points differ from percent change. Legacy amount
precision and compositional `about` checks have their own explicit policies.
All alternative readings must agree. A CPI level is not an inflation rate unless
a reviewed transformation supplies that meaning. See [calculation rules](architecture/ms2-claim-verification-flow.md#5-calculation-rules-with-examples)
and [verification code](../services/api/src/antagonist_api/verification).

### 7.4 Fixture versus real evidence

Synthetic values establish interface behavior, not real-world facts. Recorded
FRED examples retain acquisition dates and may differ from a future live query.

### 7.5 Explanation fidelity

Current explanations are produced from calculations. Proposed generation must
preserve numbers, units, dates, references and inference limits; a correct URL
alone does not establish fidelity. Forecast improvement does not prove causality.

<a id="model"></a>
## 8. Model and evaluation requirements

### 8.1 Model progression

MiniLM performs the project-trained request-time reranking. Frozen EmbeddingGemma
supplies retrieval vectors. The logistic selector/verdict tree are
[retired](research/retired-models.md); their original experiments remain historical.
Jev supplies argument extraction and grounding selections; typed rules validate
the resulting interpretation. ERE serves the result of an offline fitted
ADF/BIC predictor-selection pilot, with no request-time fitting or forecasts.
The [MS3 plan](milestones/ms3/PLAN_ms3_v2.md) still requires held-out predictive
evaluation. The separate [Vertex/W&B experiment](../experiments/pam/reranker-vertex-ai/README.md)
records tracked MiniLM training. The deployed Vertex ERE pipeline fits
the selection diagnostic and validates its bundle; it is not that training pipeline
or an out-of-sample evaluation. Cloud RAG has the trained reranker off.

### 8.2 Supervision and label integrity

| ID | Original phase | Requirement / reconciled interpretation |
|---|---|---|
| REQ-ML-001 | M2-T | Each generated example shall retain task-appropriate provenance, expected interpretation, generator/template version and family ID. Value-dependent labels additionally retain the actual observations and acquisition time; metadata-only ranking labels must not invent observation evidence. |
| REQ-ML-002 | M2-T | Every perturbed claim shall be re-executed/reviewed before labeling. Changing a date, geography, number, or operator shall not automatically label it refuted. |
| REQ-ML-003 | M2-T | Paraphrases, mutations, and examples from the same base observation/logical family shall remain in the same dataset split. Use grouped splits and document overlap checks. |
| REQ-ML-004 | M2-T | Synthetic, team-authored realistic, and naturally sourced examples shall have separate origin labels and separately reported metrics. |
| REQ-ML-005 | M2-T | The team shall prepare a small independently reviewed evaluation set. A planning target is 30–50 natural claims; shortages shall be reported rather than filled with relabeled synthetic examples. |
| REQ-ML-006 | M2-T | Evaluation thresholds and model selection shall use development data. Held-out test results shall not be repeatedly optimized against; reused test data must be redesignated as development data. |
| REQ-ML-007 | M2-T | Model artifacts shall include preprocessing/embedding revision, label map, training commit, split/data hashes, hyperparameters, seed, compatibility information, measured metrics, and loading instructions. |
| REQ-ML-008 | M2-T | Reports shall include retrieval/model and end-to-end errors, abstention coverage, counts, and known limitations. Unmeasured values shall be written as unmeasured, not estimated successes. |
| REQ-ML-009 | FUT | Any probability displayed as confidence shall have a stated target and calibration evaluation. Normalizing scores, multiplying slot confidences, or taking their geometric mean shall not by itself justify a calibrated probability. |

### 8.3 Evaluation measures

Separate retrieval ranking, semantic extraction, deterministic arithmetic,
end-to-end coverage and operational reliability. The [evaluation report](research/evaluation-report.md)
keeps the early 1/174, later 163/174 and October 20 159/174 records distinct; these
are reused development cases. None is an untouched natural-claim benchmark.
The [annotation protocol](research/annotation-protocol.md) is proposed, not
completed independent review. ERE chronological splits, calibration, forecast
losses and paired full/reduced comparisons are specified in the draft and remain
unimplemented. The pilot's notebook parity, software tests and selected live
checks establish reproduction/integration, not predictive or causal accuracy.

<a id="nonfunctional"></a>
## 9. Non-functional requirements

| ID | Original phase | Requirement / reconciled interpretation |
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

These are retained obligations. Current tests and logs cover parts of them;
independent review, provider-use decisions and measured performance need their
own evidence. No production SLA or new live health result is claimed here.

<a id="acceptance"></a>
## 10. Acceptance and traceability

### 10.1 Acceptance scenarios

Original acceptance IDs remain stable; detailed original pass conditions are in
the pinned baseline. Current interpretation:

| ID | Evidence to assess |
|---|---|
| AT-01 | Identity/package paths and link/import consistency |
| AT-02 | Clean environment, real Compose dependency chain and separately recorded reproduction |
| AT-03 | Pinned metadata acquisition/ingestion, complete chunk sets, versioned collections and exact live observations; original in-place-only/no-files wording is superseded |
| AT-04 | Real vector retrieval with provenance |
| AT-05 | Rule grounding and separately loaded trained reranker; no claim that a retired selector is active |
| AT-06 | Supported numerical comparison with valid evidence IDs |
| AT-07 | Refuted numerical comparison under the same evidence policy |
| AT-08 | Semantic abstention; incomplete raw-language eligibility classification remains disclosed |
| AT-09 | Distinct dependency/capability errors; optional reranker fallback is disclosed |
| AT-10 | Approved period/unit/arithmetic cases and explicit unsupported outcomes |
| AT-11 | Compatibility and evidence-reference validation |
| AT-12 | Actual UI/API interaction with explicit demo boundaries |
| AT-13 | Reproducible trained model, split/origin provenance and evaluation |
| AT-14 | Input limits, unsupported inference and secret-safe outputs |
| AT-15 | Historical MS2 submission/rehearsal evidence; not a new MS3 administrative checklist |
| AT-F01 | Future shared-evidence agent citation/failure behavior; not implemented |

### 10.2 Release and MS3 proposal gates

Keep course delivery, product behavior and model quality separate. The
[MS3 technical acceptance](milestones/ms3/PLAN_ms3_v2.md#14-verification-and-integrated-demonstration)
proposes one actual argument request tracing subclaims, inference, applicable
ERE output and explanation. Passing deployment alone does not establish semantic
quality; successful arithmetic alone does not establish argument interpretation.

### 10.3 Requirement-to-work-package map

| Retained families | Current evidence / proposed extension |
|---|---|
| ID/API | Contract 0.10 graph/execution/result ownership and embedded typed ERE context; coordinated Python/browser validation |
| DAT/RET | Metadata catalog/index, live point observations and a separate seven-series frozen ERE pilot; cloud pipeline/GCS bundle recorded, independent recovery remains open |
| GRD/ML | Jev extraction/typed compilation, local released reranker, six separate tracked Vertex/W&B training runs and fitted ERE diagnostic; cloud reranker off; independent acceptance and held-out forecasting remain open |
| VER/EVD | Exact per-claim calculations, factual gates and optional fixed-profile statistical context; causal inference remains unassessed |
| UI | Parent/subclaim evidence and separate ERE statistical details; discussion/screenshot demos remain separate and generated explanation remains proposed |
| OPS/NFR | Local reproducibility/CI, deployed cloud services/auth/Hosting, successful Vertex ERE and tracked reranker pipelines, correlated logging; model promotion, dashboards/alerts and operational acceptance remain open |
| AGT/FUT | Optional/deferred scope; explanation alone does not complete debate agents |

M2-S REQ-IN-005 becomes required work in the MS3 proposal; EVD-002 and relevant
GRD/UI extensions participate in that proposal. Forecast uncertainty and cloud
execution need explicit task-specific requirements, not an implicit claim that
all FUT requirements are now due. [Plan sections 12–15](milestones/ms3/PLAN_ms3_v2.md#12-work-packages-and-concrete-acceptance)
contain proposed owners, dates and completion evidence.

<a id="change"></a>
## 11. Change control and source basis

### 11.1 Authority

Latest explicit user direction governs this collaboration. Official course
instructions govern assessed obligations; versioned code/contracts establish
runtime behavior. A document update or Harel-requested draft does not establish
teammate approval. Original ADRs and evidence retain authorship and dates.

### 11.2 Change procedure

Record affected requirement IDs, motivation, producer/consumer impacts, tests,
owner and phase. Keep superseded reasoning accessible. Change contract producers,
consumers and generated artifacts together. The current documentation
reconciliation does not itself implement the proposed MS3 contracts or methods.

### 11.3 References

- [Prior SRS baseline and source list](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/SRS.md) preserve the original October 4 course/starter/FRED/tool references and dated checks.
- [Current architecture](architecture/README.md), [contracts](../packages/contracts/README.md), [test guide](../tests/README.md) and [research chronology](research/evaluation-report.md) establish the implementation/evidence navigation.
- [MS3 plan](milestones/ms3/PLAN_ms3_v2.md#3-course-engineering-obligations-and-technical-ta-feedback) separates the official course brief, Javier's written technical feedback and Harel's product commitments.

No live-service run, annotation completion, training, cloud deployment or human
bias improvement was performed or established by this documentation update.
