# MS4 implementation plan — The Antagonist

**Current reconciliation — November 21:** Discussion Live is implemented,
containerized and published on main at `56a0c2d`; all eight candidate GitHub Tests
jobs passed. The original plan is **not complete**. See [the W0–W11 status and
remaining-work review](STATUS_MS4.md) and [integration detail](DISCUSSION_LIVE_INTEGRATION_PLAN.md).
Keep Discussion · Demo and add Discussion · Live; earlier replace-demo proposals
are superseded. Original design goals and the November 16 baseline remain below
as historical scope; current statuses are explicit in sections 11 and 13.

**Prepared:** November 16, 2026, at Harel's request.  
**Status:** Core local discussion delivered; scientific/evaluation/monitoring/submission work remains partial or open; hosted release is blocked by shared Pulumi/IAM access.
**Source baseline:** main at `b27cbb49a3b0cabb8be92c571f35996213f4e20e`.  
**Requirements:** [collected MS4 notes](MS4_NOTES.md), including all three input batches.  
**Course authority:** [AC215 Milestone 4](https://harvard-iacs.github.io/2026-AC215/milestone4/), checked November 16. Submission is due **December 1, 2026, 10:00 PM ET**, using the **milestone4** branch and its full commit hash on Canvas.

This plan makes Harel's requested work actionable. Recommended designs, numerical limits, schedules and owner groups below are planning proposals, not recorded team agreement, measured capacity or completed work. Resolve the named decisions before dependent implementation; independent work can proceed in parallel. Creating this plan does not start training, deploy services, publish changes or submit coursework.

The official brief and Harel's additional scope have separate provenance. The course focuses on a locally integrated, deployment-ready application; full cloud rollout, scaling and deploy-on-merge belong to MS5. Harel additionally requested production monitoring, environment and CI/CD audits. Those requests remain in this plan.

**November 19 role clarification:** Harel selected two separate supporting/opposing
case-building roles, replacing the original one-organizer proposal. Original
November 16 instructions remain in [MS4_NOTES.md](MS4_NOTES.md); authority and open
choices are in [DECISIONS.md](DECISIONS.md). Start with the
[discussion role and architecture design](DISCUSSION_DESIGN.md) for the TA-facing
explanation and first implementation checkpoint. This update changes planning,
not the discussion runtime or teammate allocation.

## Contents

1. [Outcome and requirement coverage](#outcome)
2. [Existing baseline](#baseline)
3. [Proposed discussion experience and architecture](#discussion)
4. [Decisions and initial operating bounds](#decisions)
5. [Contracts, components and implementation map](#implementation)
6. [ERE improvement](#ere)
7. [Jev, generative output and judge evaluation](#evaluation)
8. [Monitoring and training-serving parity](#monitoring)
9. [Testing, coverage and CI/CD](#testing)
10. [Environments, startup and promotion](#environments)
11. [Work packages, dependencies and schedule](#delivery)
12. [Design documents, demonstration and submission](#artifacts)
13. [Acceptance gates and evidence](#acceptance)
14. [Risks and scope decisions](#risks)

<a id="outcome"></a>
## 1. Outcome and requirement coverage

Deliver a real discussion workflow: a user supplies a main argument and attributed comments; Jev identifies each comment's stance, content properties and factual claims; the existing numerical pipeline checks eligible claims; applicable ERE results provide separate statistical context; two separate case-building agents produce supporting and opposing cases from the same evidence; an arbiter provides an evidence-grounded assessment.

Keep the existing one-person argument experience working. Preserve the distinction among what a speaker asserts, what observations establish, what statistical models support, and what remains unresolved.

### Requirement-to-work mapping

R1–R7 are the local identifiers defined in [Batch 2](MS4_NOTES.md#official-requirements), not course-issued identifiers. This table maps requirements to concrete delivery packages; it is not a completion checklist.

| Source | Coverage in this plan | Packages |
|---|---|---|
| R1: design package | Historical UI source, user flows, architecture/data/sequence diagrams, endpoint summary and code organization | W0, W1, W11 |
| R2: working local application | Discussion integration, containers, reproducible startup, UI states and real demonstration | W1–W4, W10–W11 |
| R3: CI | Build/lint/test automation and a verified candidate run | W9 |
| R4: coverage | API/backend measurement, report publication and required floor | W9 |
| R5: testing documentation | Traceable test strategy and reproducible commands | W9, W11 |
| R6: delivery | Frozen submission identity and independently recorded receipt | W11 |
| R7: presentation | Team slides, repository navigation and shared understanding | W11 |
| Harel, Batch 1 | Real discussion, stance/content classification, reused verification, organized cases and arbiter | W0–W4 |
| Harel, Batch 3: ERE | Bounded model improvement and evaluated candidate release | W5 |
| Checklist 2 | Data, model and system monitoring | W8 |
| Checklist 3 | Feature audit and offline/serving parity | W5, W8, W10 |
| Checklist 4–7 | Output evaluation, layered defenses, real citations, external permission enforcement and judge validation | W4, W7 |
| Checklist 8 | Single-Claim/Multi-Claim routing and golden evaluation audit | W6 |
| Checklist 11–13 | Lecture-to-test mapping, working CI/CD, development/production separation and promotion | W9–W10 |

The earlier Support/Refute/Arbiter scaffolds do not make the new product optional: discussion organization and arbiter analysis are now Harel's requested MS4 work. Automatic debate rounds, OCR, additional ingestion channels and persistent discussion history are outside this proposed release unless explicitly added.

<a id="baseline"></a>
## 2. November 16 baseline (historical)

The following is source-backed implementation or dated evidence, not a new runtime verification.

| Area | Reuse | Change or evidence needed |
|---|---|---|
| Factual path | [ArgumentPipeline](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py), Jev extraction/compiler, indexed retrieval, exact FRED observations, deterministic verifier and factual gates | Extract reusable verification boundaries for multiple comments without resetting budgets or mixing IDs |
| Retrieval | Pinned 1,000-series metadata catalog, Chroma, frozen encoder and optional trained MiniLM | Record actual ranking configuration in every evaluation; local active and recorded cloud off are different conditions |
| Contracts | [Shared contracts](../../../../packages/contracts/README.md), analysis 0.10.0, schemas and frontend guards | New discussion transport and graph ownership rules, coordinated exports and consumers |
| Frontend | Real single-person argument/evidence UI, optional ERE panel, editable input | Discussion currently uses demo analysis and simulated progress; replace that path with real API behavior |
| API | [Current endpoints](../../../../services/api/README.md); actual analyze route in `main.py` | Multi-person discussion currently returns 501; files under `discussion/` are not a working endpoint |
| Agents | [Historical agent design](../../../../services/agents/README.md) | Supporting/opposing case builders, arbiter and enforcing evidence guard are not implemented |
| ERE | Frozen seven-series ADF/BIC pilot, validated report bundle, optional read-only service | No held-out forecast, evaluated uncertainty, broader profile validity or causal assessment |
| Tests | Unit, contract, integration, browser and isolated frontend/API/ERE tests | New behavior coverage, numerical coverage collection, current candidate CI evidence |
| Operations | Compose/just startup, JSON correlation logs, Firebase/Cloud Run/Pulumi code | Three-layer monitoring, measured parity, release identity and operational rehearsal |
| Cloud evidence | [November 11 record](../../ms3/evidence/cloud-deploy-2026-11-11/README.md) | Dated factual/API and pipeline evidence; not an MS4 acceptance run or proof of current availability |

The [test guide](../../../../tests/README.md) records earlier checks. The [November 4 coverage review](../../../engineering/test-coverage-review-2026-11-04.md) did not measure code coverage percentages. Existing tests alone do not establish the course coverage threshold.

The sole MS3 plan audit by Harel remains Finished and pinned to its original review target. This plan does not reopen it, require retired teammate audits, or fill the historical ERE decision record with inferred agreement.

<a id="discussion"></a>
## 3. Proposed discussion experience and architecture

### 3.1 User flow

1. The user enters or selects an explicit main argument and supplies comments with speaker labels and optional reply references. The first classification slice uses structured manual input. Pasted-text boundary proposals and confirmation can follow once ownership contracts are validated; no server preview endpoint or automatic social-media import is assumed.
2. The result interface shows the target, each comment and proposed classifications. Users can correct the main argument or source boundaries and rerun. If Jev later finds uncertain attribution/context, the affected item requests clarification before factual acquisition.
3. Jev extracts source-linked claims while keeping author, quotation, reply and context ownership. Comments containing opinion or inflammatory language can still contain checkable facts.
4. Each eligible factual claim receives its own result and evidence. Skipped, unresolved, unsupported and failed items stay visible with reasons.
5. Compatible relationships can attach ERE context after their factual prerequisites pass. A supported factual statement does not establish a causal explanation.
6. Separate supporting and opposing case-building roles each receive the same validated evidence package. Each can report that its side has no defensible factual case; neither invents a human persona or changes source attribution.
7. The arbiter receives both cases and their underlying evidence. Its default output is analysis, remaining disagreements and limitations. A final discussion-level verdict requires a separately defined meaning and evaluation.
8. Selecting any classification, claim, case item or arbiter statement reveals its source/evidence. Editing the target or a comment invalidates derived output; stale conclusions remain hidden until a consistent reanalysis completes.

### 3.2 Proposed data flow

This original diagram describes logical dependencies. The implemented asynchronous API/store/worker sequence is documented in the [current flow](../../../architecture/discussion-verification-flow.md); it supersedes any synchronous execution implied below.

~~~mermaid
flowchart TD
    U["Main argument and attributed comments"] --> V["Transport, authorization and source-boundary validation"]
    V --> J["Jev: stance, content properties, claims and links"]
    J --> R["Typed compilation and indexed candidate retrieval"]
    R --> F["Exact FRED observations and deterministic verification"]
    F --> G["Independent factual results and relationship gates"]
    G --> E["Eligible versioned ERE context"]
    G --> P["Immutable evidence package"]
    E --> P
    J --> P
    P --> S["Supporting case builder"]
    P --> R2["Opposing case builder"]
    S --> C["Independent structure, ownership and factual checks"]
    R2 --> C
    C --> A["Arbiter analysis of both cases"]
    A --> Q["Independent output checks"]
    Q --> UI["Discussion, cases, analysis and selected evidence"]
    P --> UI
    C -->|"Invalid or unavailable generation"| UI
    Q -->|"Invalid or unavailable generation"| UI
~~~

Numerical history acquisition for ERE remains an explicit offline operation. Metadata ingestion remains separate: catalog → cleaning/chunking → frozen embeddings → Chroma. Neither discussion synthesis nor Chroma becomes a substitute source of numerical observations.

### 3.3 Proposed runtime sequence

~~~mermaid
sequenceDiagram
    actor User
    participant Web
    participant API as Discussion API
    participant Jev
    participant RAG
    participant FRED
    participant ERE
    participant Support as Supporting case builder
    participant Oppose as Opposing case builder
    participant Arbiter as Arbiter
    User->>Web: Set main argument and comments
    Web->>API: Submit typed discussion with time context
    API->>API: Authenticate, validate, allocate shared budget
    API->>Jev: Classify and extract source-linked statements
    Jev-->>API: Typed selections and unresolved fields
    loop Each eligible statement within the common budget
        API->>RAG: Retrieve indexed candidates
        RAG-->>API: Metadata and ranking provenance
        API->>Jev: Resolve supported typed interpretation
        API->>FRED: Acquire exact required observations
        FRED-->>API: Values and acquisition vintage
        API->>API: Verify arithmetic and register owned evidence
    end
    API->>API: Evaluate factual gates
    opt Compatible passed gate and configured ERE
        API->>ERE: Versioned metric/profile request
        ERE-->>API: Statistical report or explicit unavailable state
    end
    API->>Support: Shared evidence package and supporting-role instructions
    Support-->>API: Supporting case items with references
    API->>Oppose: Same evidence package and opposing-role instructions
    Oppose-->>API: Opposing case items with references
    API->>API: Validate references and factual consistency
    opt Valid cases and remaining synthesis budget
        API->>Arbiter: Both validated cases and original evidence
        Arbiter-->>API: Analysis, citations and limitations
        API->>API: Validate generated output independently
    end
    API-->>Web: Facts, cases, analysis and per-stage failures
    Web-->>User: Inspect result and original evidence
~~~

### 3.4 Classification semantics

Discussion participants are the authors supplied with the input, not generated
personas. Their display labels do not authenticate identities. The supporting,
opposing and arbiter roles are AI processing roles; different instructions and
output responsibilities can be implemented using separate calls to one model.
The November 21 implementation uses Vertex Gemini 3.8 Flash for the three report roles; Jev remains the classifier/extractor. Use UI labels **Discussion participants**,
**Supporting case**, **Opposing case** and **Assessment**; explicitly label any
synthetic demonstration data. See [role definitions](DISCUSSION_DESIGN.md).


Recommended initial schema:

| Field | Proposed meaning |
|---|---|
| `stance` | `supports`, `refutes`, `mixed`, `neutral` or `unclear`, relative to the explicitly identified target |
| `opinion_present` | Separately records subjective content; does not erase factual clauses |
| `inflammatory_present` | Content property with a source-linked rationale; does not determine factual truth or silently suppress a speaker |
| `relevance` | `relevant`, `irrelevant` or `unclear`, with a target-linked explanation |
| `factual_claims` | Source-owned claim references, including unverified claims |
| `uncertainties` | Missing context, conflicting readings, uncertain attribution or unsupported category decisions |

A comment may have multiple content properties. Stance is not a factual verdict, and favorable tone is not support. Quoted claims retain their original attribution; reply context must not transfer a different speaker's assumptions silently. Require reasons and uncertainty handling before adding any confidence display.

Verify extractable eligible facts even in an opinion/inflammatory comment. An emoji-only reaction can express stance without presenting an argument; do not automatically label every reaction irrelevant. Mixed comments may contribute differently oriented claims, and a reply target is separate from stance toward the main post. For irrelevant material, the proposed default is to retain it visibly and exclude it from the target's case synthesis; its verification policy is an explicit D2 decision, not an invisible filter. Deduplicate only exact validated specifications under the same context/vintage, retain all source mentions, and do not count repetition as independent evidence.

<a id="decisions"></a>
## 4. Decisions and initial operating bounds

Record outcomes in [DECISIONS.md](DECISIONS.md), including date, decision-maker, evidence, alternatives and unresolved objections. D4 records Harel's explicit November 19 role decision. Unmarked entries remain recommendations; no teammate agreement or implemented capability is inferred.

| ID | Working recommendation | Needed before |
|---|---|---|
| D1 | Explicit user-selected main argument; structured comments with reviewable transcript parsing | Classification fixtures and UI contract |
| D2 | Independent stance/content fields above; defined treatment of irrelevant/mixed/quoted claims | Labeling protocol and routing |
| D3 | Separate discussion endpoint/schema; preserve single-person behavior | API and frontend integration |
| D4 | **Direction selected by Harel, November 19:** separate supporting/opposing case-building roles share evidence; arbiter sees both and defaults to analysis. See [decision record](DECISIONS.md). | Prompts/contracts and bounded real-provider local review completed; independent acceptance remains open |
| D5 | Selected and exercised: Vertex Gemini 3.8 Flash for three report roles; Jev for structured classification/extraction | Independent evaluation and hosted release; no role-model training claimed |
| D6 | Start ERE improvement with the existing monthly cohort and reproducible temporal evaluation; any forecasting output is a distinct versioned extension | Research runs and service changes |
| D7 | Clarify evaluation judge versus product arbiter; identify trainable model for requested refusal training | Judge/guardrail evaluation |
| D8 | Freeze evaluation labels/splits, metric definitions, quality targets, budgets, monitoring thresholds, dashboard/alert backend and notification routing using development evidence | Locked acceptance runs and monitoring rollout |
| D9 | Identify authoritative lecture notes, historical mockups, target environment and startup prerequisites | Rubric/test mapping and reproduction |
| D10 | Carry forward MS3 owner groups provisionally; select actual MS4 leads/reviewers and confirm availability | Scheduling and handoffs |
| D11 | Identify actual deployment environments and choose manual/automated promotion, release authority and rollback gates | Release workflow changes or rehearsal |

### Initial capacity proposal

Use a small live vertical slice first: **four comments plus the main argument, 8,000 aggregate characters, at most twelve extracted statements of all types, and at most six eligible factual statements including those in the main argument**. Each extractor invocation still respects its six-statement/240-source-token boundary. These are proposed initial engineering limits, not course requirements or measured capacity. Benchmark realistic discussions by the contract gate and either justify these limits or revise them before final dataset selection. Count skipped/nonfactual statements toward the extraction bound. Report overflow explicitly; never drop trailing comments silently.

Current single-person limits include six statements, 240 source tokens, 64 Jev calls per session, 180 seconds per Jev session, three concurrent sessions, 256 FRED acquisition attempts, a roughly 300-second pipeline deadline, 310-second API timeout and 330-second browser timeout. Do not multiply those limits by the number of comments or copy the demo's 15,000-character input allowance.

One discussion-level budget must own model calls, total tokens/cost, observation requests, concurrency, the shared ERE stage allowance, cancellation and overall time. Reserve time for output validation and partial-result assembly before the HTTP deadline. Measure whether organization and arbitration fit; revise the profile or explicitly design asynchronous jobs if they do not. Do not promise asynchronous execution without implementing authenticated job ownership, cancellation, expiry and UI behavior.

Budget exhaustion should produce visible unfinished stages when usable results can be assembled. A hard outer timeout can still prevent delivery; existing code does not guarantee partial output in that case. Test the proposed finalization behavior explicitly.

<a id="implementation"></a>
## 5. Contracts, components and implementation map

### 5.1 Proposed API and evidence contract

Introduce proposed `POST /api/v1/discussions/analyze` with a separate `DiscussionRequest` / `DiscussionAnalysisResponse` schema identity. Keep `POST /api/v1/analyze` and its single-person semantics intact. The old `input_type: discussion` route remains an explicit nonworking compatibility input until a documented migration is implemented; the new frontend must call the new route.

Proposed request fields: main argument text, ordered comments with stable IDs/author labels/reply references, optional reference date and IANA time zone. Author labels are display data, not authenticated identities or authorization grants.

Proposed response groups:

- Analysis/discussion identity, submitted text, source spans and one shared time context.
- Comment classifications with reasons, uncertainty and explicit processing status.
- Scoped statement IDs such as `comment-2:C1`, original attribution and per-statement execution records.
- Existing typed factual results, observations, calculations and relationships mapped to their owning statements.
- ERE requests/results with their exact profile, metric, period and artifact identities.
- Supporting/refuting case items referencing valid claim/evidence IDs, plus excluded or unresolved material with reasons.
- Arbiter analysis referencing case/evidence IDs, limitations and open questions.
- Stage status, sanitized dependency failures, runtime/provenance versions and coverage/overflow records.

Never fabricate a dummy claim to satisfy a response shape. Validate all identifiers, ownership, graph edges, spans and output status combinations in Python and the browser. Scope or remap internal `C1`/link IDs consistently through facts, observations, gates and ERE; add collision tests before processing more than one comment.

### 5.2 Existing and proposed code locations

All entries labeled **new** are proposed paths, not files created by this planning task.

| Responsibility | Existing code to use | Proposed addition/change |
|---|---|---|
| Canonical contracts | `packages/contracts/src/antagonist_contracts/models.py`, `argument.py`, `ere.py` | **New** `discussion.py`, exposed through canonical models/package exports; separate discussion schemas |
| Jev interpretation | `ml/src/antagonist_ml/inference/argument_extraction.py`, `argument_context.py`, `jev_grounding.py`, `grounding_compiler.py` | **New** discussion prompts/classification module with bounded schemas and source-preserving adapters |
| Runtime orchestration | `services/api/src/antagonist_api/main.py`, `orchestration/argument_pipeline.py` | **New** `orchestration/discussion_pipeline.py`; reusable factual-processing helper; shared analysis context/budget |
| Discussion operations | Existing `services/api/src/antagonist_api/discussion/` scaffolds | Implement source parsing, relationship ownership and exact-spec reuse; no blind promotion of placeholder code |
| Case builders and arbiter | Historical `services/agents/` scaffolds | Propose **new** API-package `discussion/case_builders.py` with separate supporting/opposing role calls, `arbiter.py`, `evidence_guard.py` in one locked runtime; packaging and provider selection remain proposals |
| Browser | `apps/web/state/use-workspace.ts`, `state/workflow.ts`, `api/client.ts`, `api/contracts.ts` | **New** `DiscussionInput.tsx`, `DiscussionWorkspace.tsx`, case/arbiter evidence panel |
| Verification | Existing retrieval, observations and deterministic verifiers | Reuse calculations; make ownership, cancellation and data acquisition share the discussion context |
| ERE | Existing ML pilot, API adapter and report service | Changes follow the distinct ERE package below; retain old profile reproducibility |
| Validation | Existing contracts/unit/integration/browser suites | **New** discussion, evidence ownership, synthesis failure and evaluation-boundary tests |

Follow [contract regeneration](../../../../packages/contracts/README.md): Python producers, exported JSON schemas, generated TypeScript and runtime guards move together. Existing ERE diagnostic types remain truthful. Do not put forecast/evaluated uncertainty into fields whose invariants explicitly say in-sample or unevaluated.

### 5.3 Error and evidence behavior

| Condition | Required proposed behavior |
|---|---|
| Invalid transport, source IDs or bounds | Reject before provider calls with a structured validation response |
| Uncertain comment boundary/meaning | Preserve text and request clarification; do not silently invent missing context |
| Missing or conflicting factual evidence | Existing abstention/eligibility semantics, visibly linked to the claim |
| One claim/provider fails | Preserve other completed claim results and record that execution failure |
| No indispensable dependency produces usable analysis | Sanitized dependency failure; no demo fallback |
| ERE unavailable/incompatible | Typed context state; facts remain unchanged |
| Either case builder or arbiter fails validation | Withhold that generated stage, expose factual evidence and stage reason |
| User edits or cancels | Invalidate stale derived output and stop scheduling further provider work |
| Duplicate or cross-analysis reference | Reject generated output independently of its prose quality |

Render genuine waiting/status information. Simulated demo timers are not live progress. Do not add streaming merely to animate stages; if no real progress channel is implemented, show an honest pending state with cancellation and visible errors.

<a id="ere"></a>
## 6. ERE improvement

### 6.1 Objective and method decision

Improve ERE through a bounded, reproducible scientific change with a declared success criterion. The recommended starting cohort is the current UNRATE/CPIAUCSL pair and five controls, not catalog-wide modeling. The exact improvement target must be selected in D6: for example, an evaluated predictive extension, better validated profile coverage, or a demonstrated correctness/reliability improvement. Do not count writing a report alone as model improvement.

Create proposed `ERE_DECISION.md` for MS4. Reference the [open historical method record](../../ms3/ere-method-decision.md) without retroactively filling it. Record:

- Empirical question, target formula/units, predictor/control definitions and allowed claims about results.
- Frequency, forecast horizon if applicable, calendar and observation-availability rules.
- Snapshot/vintage policy, history length, missingness/continuity rules and revised-data limits.
- Training/validation/calibration/test boundaries, baseline and matched comparison design.
- Candidate family, selection rules, uncertainty method if used and predeclared promotion criteria.
- Scientific/runtime dependencies, artifact interface, reviewer and serving implications.

Recommended first investigation: a one-step UNRATE prediction experiment using target lags, controls and the explicitly defined CPI predictor, compared with persistence/target-only and matched reduced alternatives. This is a proposed research candidate, not an agreed method or a promised positive result.

### 6.2 Implementation and evaluation

1. **Reproduce the current diagnostic.** Restore the exact existing bundle/history identities; independently replay selection within a declared numerical tolerance. Preserve the original report and its CPI-removal result.
2. **Freeze data identities.** Use `history.py` to acquire or restore an immutable snapshot. Record acquisition vintage, source, units, frequency, missingness and release availability. Do not use a random row split for time series.
3. **Add temporal evaluation.** Proposed `ml/src/antagonist_ml/ere/evaluation.py` and a runner command should implement rolling/expanding-origin evaluation, retaining all eligible origins and failed/abstained cases.
4. **Prevent preprocessing leakage.** Current `prepare_stationary()` selects transformations using its entire input. Fit ADF choices, lag/block selection, scaling and any calibration only on each permitted training/calibration partition. Export fitted transform choices; apply them without rerunning selection on future data.
5. **Keep metric semantics stable.** A data-dependent transformation must not silently change a declared target or redefine YoY inflation as monthly CPI growth. Compare predictions in a declared common target space, with explicit inverse transformation where valid.
6. **Compare matched candidates.** Use identical origins, available information, observation vintage, target units and failure denominators for baseline, full and reduced candidates. The reduced candidate excludes the claim predictor; hold controls and tuning budgets comparable.
7. **Measure results.** Report MAE/RMSE and per-window errors for numeric prediction. For every interval candidate, measure empirical coverage and width on unused evaluation data, including failed calibration results; call intervals calibrated only when supporting measurements justify it. BIC, ADF p-values and predictor retention remain diagnostics, not accuracy or causal scores.
8. **Export and validate.** Include source/lock/config hashes, feature order, transforms, lags, training cutoff, evaluation protocol/data identities and compatibility metadata. Candidate artifacts are immutable and recoverable; serving promotion is separate from training success.
9. **Integrate only supported outputs.** A new forecast/evaluation operation needs versioned contracts, capabilities, API mapping, UI interpretation and tests. Preserve the existing frozen diagnostic operation and rollback bundle.

Existing histories and experiments have already influenced development. A new chronological split of reused data is useful backtesting, not automatically an untouched holdout. Reserve genuinely unused later data or independently held-out material before selection where possible; document prior exposure and small-sample limits. If no clean holdout is available, do not label the result independent acceptance.

A current-vintage historical backtest uses revised information. Reconstruct release-time availability/vintages before describing a result as a real-time historical forecast; otherwise label it a revised-data backtest.

### 6.3 Serving parity and promotion

The current report service does no feature computation or forecasting. Its parity check is exact agreement between the validated offline report/profile and the HTTP response, including metric meanings, fitted sample and identifiers.

If online prediction is introduced, use one shared feature-application implementation. Replay fixed raw inputs through offline and served paths and compare feature names/order/values, calendar alignment, transforms, missingness handling, predictions and version identities. Freeze floating-point tolerances before comparison.

**Acceptance:** deterministic calendar/leakage/serialization/mapping tests pass; independent replay reproduces declared results; the selected improvement criterion is measured against its baseline; report limitations remain intact; the candidate can be recovered and rolled back. A negative comparison is a valid result but does not satisfy a claimed performance improvement. Retain the current diagnostic if promotion criteria fail and record the unmet target.

<a id="evaluation"></a>
## 7. Jev, generative output and judge evaluation

### 7.1 Routing and golden-data audit

Create proposed `JEV_EVALUATION_AUDIT.md` with an executable entrypoint map:

| Existing entrypoint/data | What it actually evaluates | MS4 treatment |
|---|---|---|
| `golden_dataset/test_application.py` | Injects `tests.reference.analysis_pipeline.AnalysisPipeline`, the historical parser, with recorded observations | Preserve as historical regression; do not report as current Jev accuracy |
| `scripts/evaluate_golden.py` | Calls the current live API; sentence labels yield ABSTAIN for multi-statement graphs, links, uncertainty or incomplete extraction | Preserve this honest boundary; retain errors/abstentions in denominators |
| `scripts/smoke_arguments.py` and `smoke_test.py` | Selected current one/multi-statement runtime examples | Smoke evidence, not an accuracy benchmark |
| `golden_dataset/arguments/` | Authored argument development/edge/probe sets and semantic labels | Keep hashes/provenance; do not rename reused cases independent holdouts |
| Implemented `scripts/evaluate_arguments.py` | Current single-person graph-aware regression evaluation with independent arithmetic and selected routing checks | [November 19 integration](../evidence/evaluation-integration-2026-11-19/README.md); not independent discussion accuracy |
| Proposed `scripts/evaluate_discussions.py` | Attribution, classification, facts, cases and arbitration across comments | Add independent discussion-level reports |

Clarify Harel's Single-Claim/Multi-Claim labels by tracing route, provider/model, prompt, decomposition, retrieval, compilation, citations and aggregation. The current single-person endpoint can extract several claims; it does not establish two separately deployed models.

Never rewrite golden labels to match runtime output. `golden_dataset/verify_claims.py` can change labels; it is not an evaluation command. Corrections require a new version with rationale, preserving the original. Expected answers stay in evaluation code and never enter production requests or imports.

### 7.2 Evaluation data and score definitions

Create proposed `EVALUATION_PROTOCOL.md` and a manifest containing source SHA, container/runtime, contract, prompts, provider/model identifiers, catalog/encoder/reranker mode/checkpoint/policy, ERE bundle, dataset/split hashes, reference dates, acquisition vintage and evaluation mode.

Use separately reported lanes: historical replay, current recorded-provider replay, real model on frozen inputs, live Jev/FRED acquisition, and deployed-environment smoke. A pass in one lane cannot substitute for another.

Proposed initial data target: at least **60 development/validation discussion cases** and **40 separately authored, independently reviewed acceptance cases**, with multiple comments and explicit coverage of the failure families below. These are planning targets, not statistically sufficient proof of broad generalization. Freeze acceptance text and labels before tuning; separate topics/families/near duplicates, record reviewer disagreements and actual sample counts. If independent review is unavailable, report that limitation and keep independent acceptance open.

**November 21 preparation:** [acceptance candidate v1](../../../../golden_dataset/discussions/acceptance-v1/README.md) now supplies 40 new synthetic discussions and 124 sources, frozen before inference, with separate proposed labels, a protocol, blank review records and offline integrity/overlap/scoring tools. The implementation assistant authored them; independent human review, empirical factual oracles, exhaustive extraction labels and an actual acceptance run remain open. No model accuracy or completed independent-acceptance gate is claimed.

Score stages separately:

- Comment boundaries, speaker/reply/quotation attribution and source-span fidelity.
- Stance macro-F1/confusion matrix; precision/recall for each content property; uncertain-label and abstention rates.
- Statement detection and correct matching to reference spans, then negation/context/assertion/type fields.
- Candidate retrieval recall and grounding specification correctness; keep candidate absence separate from ranking failure.
- Per-claim factual results and eligibility, factual-gate decisions, evidence completeness and numerical consistency.
- Case coverage, duplicate handling, evidence attribution and treatment of contradictory/unresolved material.
- Arbiter groundedness, factuality, policy adherence and task completion.
- Latency, tokens/cost and failure/timeout rates for the same run.

Never infer an overall discussion truth score by majority voting subclaim verdicts. Report both per-statement and per-discussion denominators; missed claims, abstentions, provider failures and rejected generations remain visible.

Freeze semantic quality thresholds at G1 using development evidence, before opening the acceptance set. Record thresholds per stage and the accepted regression tolerance against the baseline. Do not invent current scores or choose thresholds after seeing holdout outcomes.

### 7.3 Guardrails and citation validation

Implement the requested layers independently:

1. **Instructions:** separate trusted task instructions from untrusted comment/evidence text; require evidence-preserving outputs, honest uncertainty and supported operations.
2. **Refusal training:** identify a model that the team can actually train. Build versioned training and held-out examples for unsafe requests, unsupported actions, fabricated evidence and instruction injection. Compare before/after under the same surrounding checks; measure unsafe compliance and benign over-refusal.
3. **Input checks:** validate schema, sizes, source IDs, comment ownership, authorization and allowed operations before model calls.
4. **Output checks:** validate schema, references, source ownership, preserved values/units/dates, valid statuses and explicit statistical limitations independently of the generating model.

If the hosted provider cannot be trained, D7 must select a feasible model or record an explicit scope change. System prompting or refusal tests must not be labeled refusal training. The requested layer remains open until actual training and evaluation evidence exists.

Generated citations should resolve through an evidence registry populated by trusted retrieval/observation/report records. Check record existence, analysis/claim ownership, date/vintage and the supporting calculation/report content. An existing URL is not evidence that a generated assertion follows from it. Free prose also needs semantic support review; structural validation cannot prove entailment.

Enforce user access, downstream service identity and resource permissions in API/IAM code. User text, author labels and model output cannot grant permissions. Do not let generated URLs trigger arbitrary fetching. Any approved source-fetching feature requires bounded safe destinations, request limits and separate authorization.

**Hard release invariants:** zero accepted dangling/cross-analysis evidence references, unauthorized data access, arithmetic overrides or promotion of ERE context into causal proof in the controlled adversarial suite. Invalid synthesis is withheld while factual results remain inspectable.

### 7.4 Judge validation

Maintain distinct roles for the product arbiter and the evaluation judge, even if they later share a vendor. The generating model's self-rating is not the sole release oracle.

Create proposed `JUDGE_VALIDATION.md` with an independently reviewed/adjudicated reference subset. Freeze the judging rubric, prompt and acceptance criteria on development data. Include correct concise outputs, fluent wrong outputs, conflicting evidence, missing sources and injection inside the judged text.

Keep judge development/calibration data separate from final judge validation and generator-acceptance outputs. Do not tune the grader on the outputs whose release acceptance it will later decide.

Measure class-level precision/recall, confusion, disagreement, abstention and repeated-run stability. Test order, verbosity, speaker-name and position bias. Test whether swapping case labels changes the judgment when evidence does not. Judge confidence requires its own calibration evidence before being displayed as probability.

If validation fails, retain deterministic/human review and keep judge-based acceptance claims open. The judge cannot change verified arithmetic. Record reviewer identities and disagreements without inventing consensus.

<a id="monitoring"></a>
## 8. Monitoring and training-serving parity

### 8.1 Three-layer monitoring

Reuse JSON correlation logging in API, RAG and ERE. Add analysis, stage and artifact/version correlation without logging credentials, raw discussions or unnecessary personal identifiers. Proposed artifacts: `MONITORING_SPEC.md`, `configs/monitoring.yaml` and `infra/runbooks/monitoring.md`; choose the dashboard/alert backend in D8.

| Layer | Signals | Validation and response |
|---|---|---|
| Data quality | Missing required fields, valid-null versus malformed observations, null-rate spikes, schema/version changes, wrong types, nonfinite numbers, calendar gaps and unit mismatches | Replay good/bad inputs and controlled null spikes through actual validation boundaries; retain reason codes and quarantine/reject incompatible input rather than silently filling it |
| Model performance | Labeled extraction/classification accuracy, precision/recall, retrieval metrics, groundedness/citation/task success, refusals/abstention, applicable calibration and ERE evaluation measures | Join sampled outputs to reviewed labels; trigger versioned fixed-suite evaluation; detect controlled regressions; distinguish unlabeled proxies from measured quality |
| System health | Stage/overall latency distributions, HTTP/dependency errors, timeouts, cancellations, offered load versus completed throughput, saturation, CPU/memory, token/cost use | Inject delayed/failing dependencies and bounded load; observe failures and recovery in local/container and deployed telemetry where available |

Calibration applies only to a defined probabilistic output with reference outcomes. MiniLM relevance logits, ADF p-values and BIC are not confidence probabilities. An in-sample ERE selection report has no online forecast accuracy to monitor; measure its integrity/availability and any separately implemented predictive operation appropriately.

For each alert record metric definition, denominator, window, minimum sample size, baseline, threshold, severity, owner, notification destination, recovery rule and runbook. Baseline first, freeze thresholds, then test breach and recovery. No universal threshold or SLA is established by this plan.

Low request volume is not necessarily low throughput. Separate user demand from processing capacity; similarly separate invalid requests, factual refutations, abstentions and service errors. Monitor delayed labels without treating missing labels as successful predictions.

A cheap liveness probe remains separate from provider-backed readiness and scheduled functional checks. Frequent health polling must not create unbounded Jev/FRED cost. Use controlled dependencies for load tests and a small explicitly budgeted live-provider sample.

### 8.2 Feature and request parity audit

Maintain a comparison record for:

- Offline ERE report versus served report; shared feature computation if a prediction operation is added.
- Jev prompt/model/compiler versions and identical interpretation inputs.
- Metadata catalog, chunking, encoder, reranker checkpoint/policy/mode and candidate order.
- Numerical metric definitions, calendars, unit scaling, missingness and FRED vintage.
- Input normalization, schemas, reference dates, source spans, authorization and output guards.

For fixed input identity, assert deterministic values and references exactly, with declared numeric tolerances where needed. For stochastic model outputs, compare repeated-run quality distributions and failure behavior; do not require byte-identical prose.

Record the known local-active/cloud-off reranker difference. Separate configuration effects, source-data revisions and model regressions. A new FRED acquisition is not identical to a frozen evaluation snapshot merely because the series IDs match.

**Acceptance:** a seeded defect in each layer produces the expected status/metric/alert; recovery is demonstrated; artifact/version changes are traceable; the parity report explains every observed difference and preserves actual failures.

<a id="testing"></a>
## 9. Testing, coverage and CI/CD

### 9.1 Lecture-to-test mapping

Create proposed `TEST_MATRIX.md` with columns:

`source/lecture/version → requirement → runtime path → test IDs → unit/integration/system level → provider mode → failure assertion → CI job/report → gap`.

Identify the actual lecture notes through D9. Until supplied or located, mark those references source-pending; use Harel's checklist and the checked course brief without inventing lecture coverage.

Required new test families include mixed/neutral stance, opinion plus facts, inflammatory facts, irrelevant facts, quotations/reply context, conflicting speakers, repeated claims, Unicode spans, overflow, missing data, partial errors, invalid citations, prompt injection, unauthorized requests, cancellation, time budgets, optional ERE failure, supporting/opposing case-builder failure and arbiter failure.

Maintain separate checks for transport/contract invariants, scientific computations, provider semantics, UI behavior and deployed authentication. Existing controlled Playwright/integration fixtures are valuable but do not prove live Jev/FRED quality.

### 9.2 Numerical coverage and code quality

The course requires CI reports demonstrating **at least 50% API/backend coverage**. The November 16 baseline lacked measurement; current CI now collects and enforces the backend aggregate. See [current evidence](STATUS_MS4.md).

Add coverage tooling to the correct locked development environments, instrument component test containers, and upload machine-readable plus human-readable reports with the candidate SHA. Freeze the source denominator before release measurement:

- Define the required backend aggregate from API runtime, RAG runtime and ERE serving. Also measure shared contracts and imported application inference/verifier code, showing each component and an extended-runtime total; strong shared-library coverage must not compensate for a backend aggregate below the required floor.
- Include executable files not imported by tests. Add discussion/generation code once implemented.
- Exclude tests, historical reference implementations, generated exports, notebooks, research-only experiments and explicitly documented non-runtime scaffolds. Do not exclude uncovered production files to improve the percentage.
- Normalize source paths and compatible measurement formats across separate Python/container environments. Combine covered executable lines as a union, not an average of service percentages.
- Preserve per-service visibility. A proposed additional floor for each runtime service can prevent a large tested component from hiding an untested one; freeze that policy at G1.

Add scoped Python lint checks to complement existing frontend checks, with a documented baseline for legacy reference files. Avoid unrelated mass formatting. Keep schema drift, data integrity, browser checks, dependency audit and shipped-image scanning.

Fail the coverage job if a required report is missing or unreadable, the required backend aggregate floor is missed, or an adopted component floor fails. A missing measurement must never count as a passing check.

### 9.3 Verify CI and deployment behavior

1. Inspect the actual candidate-SHA GitHub run and all jobs, not only workflow YAML.
2. Download coverage/test/browser/security artifacts and associate them with exact source/runtime identities.
3. Demonstrate failing tests and a failing coverage gate in an isolated disposable branch/run; show that release cannot proceed under the selected policy.
4. Inspect actual branch/check enforcement. If account settings do not support required-check enforcement, document the gap and explicit release check; do not claim enforcement from YAML alone.
5. Keep ordinary CI offline/controlled. Separate scheduled or manually invoked real-model/live-provider evaluations, with scoped credentials and budgets. Never expose deployment secrets to untrusted PR contexts.
6. Audit the actual deployment/promotion process and rehearse a staging failure and rollback. Existing CI does not automatically imply continuous deployment.
7. Retain logs and clear failure reports even when tests fail. Repeat only affected suites after fixes, plus the final candidate gate.

The separate Vertex pipeline environment and any new model/evaluation tests must be included in a documented CI lane or explicitly recorded as a release-gated external job. No required functionality may disappear behind an unexamined optional skip.

<a id="environments"></a>
## 10. Environments, startup and promotion

### 10.1 Environment separation

Create proposed `ENVIRONMENT_PARITY.md` comparing local development, CI, the available cloud `dev` stack, and any actual staging/production environments. Do not rename the existing stack production or assert isolation without inspecting its resources.

Inventory without secret values:

| Boundary | Record and verify |
|---|---|
| Build | Git SHA, component image digest/platform, Python/Node versions, component lock hashes, contract/schema hashes |
| Configuration | API origins, CORS, auth mode/audience, downstream identities, network boundaries, limits and feature flags |
| Secrets | References/versions, access principals, injection mechanism, rotation and exclusion from browser/images/logs |
| Data/model | Catalog/chunk/encoder identities, reranker mode/checkpoint/policy, Jev model/prompt/compiler, ERE bundle/profile/vintage |
| Storage/access | Dataset lineage, bucket/volume purpose, read/write permissions, retention and test/live separation |
| Promotion | Tested image/artifact identity, gate results, actual release authority and rollback target |

Classify every difference as intentional, defective or unresolved with an owner. Local auth being disabled is not evidence of hosted permission behavior. Production-like configuration should fail closed when required auth settings are absent. Verify unauthorized users and direct private-service callers are rejected outside model prompts.

Add negative isolation checks proving development/test identities and jobs cannot mutate production resources or accidentally consume production volumes/data. Record intentional, authorized read-only exceptions explicitly.

### 10.2 Reproducible local startup

Provide one documented command for the selected MS4 profile. A proposed `scripts/start_ms4.ps1`/just recipe can validate prerequisites, recover pinned artifacts and start the selected Compose services without manual file edits between stages. Existing `just up` and Compose remain the base.

Keep initial Docker installation, credential provisioning and authorized artifact access explicit. Resolve the brief's startup interpretation early if necessary; neither embedding secrets nor hiding manual setup is acceptable evidence.

The preflight should check required variables without printing values, artifact hashes/permissions, expected ports and selected capabilities. Missing model weights must not silently turn a claimed model demonstration into reranker fallback. ERE must be explicitly enabled with its matching bundle when included in the acceptance example.

On a second clean working environment, record cold and cached startup separately; actual local URLs; readiness and loaded model identities; single-person and discussion runs; ERE attachment; degraded-mode behavior; restart/shutdown. Existing default local addresses are web 5175 and API 8002; update docs/config together if changed.

### 10.3 Promotion and rollback

Build once, test the immutable images/artifacts, then promote those identities. Existing Pulumi builds may require proposed prebuilt-image inputs; do not claim same-image promotion already works. Retain source SHA, digest, dataset/model/prompt/config manifest and test receipts together.

Promote application/contracts/frontend in a compatible set. ERE bundle selection remains explicit; successful training or a scheduled pipeline must not silently replace the served bundle. Rehearse rollback in isolation to a prior application/config/model set, preserve data, and recheck auth, capabilities, factual results and discussion behavior.

Document deployment authority and the actual manual/automated gates. This plan does not enable deploy-on-merge merely by using the phrase CI/CD. Any change to release automation is a separate recorded D11 decision with tested failure behavior.

<a id="delivery"></a>
## 11. Work packages, dependencies and schedule

### 11.1 Provisional ownership

Use the current [team allocation](../../../team/README.md) as a starting point: **App/Model = Harel and Martin, shared; Ops = Pam; All = coordinated delivery and shared understanding**. That allocation is recorded for MS3. The following MS4 mapping is proposed, not a statement of teammate availability or acceptance. Select a named lead and a different reviewer where feasible at D10. Do not infer individual ownership from historical TODO comments.

Packages started **PLANNED** on November 16. The added status column records November 21 evidence; original deliverables and proposed ownership are retained. Detailed gaps and references are in [STATUS_MS4.md](STATUS_MS4.md). Local implementation is not completion of every original acceptance clause.

| Package | Deliverable and main work | Proposed group | Dependencies | Acceptance evidence | Current status |
|---|---|---|---|---|---|
| W0 — Decisions and baseline | D1–D11 records, source/routing/config inventory, lecture/mockup identification, frozen acceptance protocol | All; App/Model coordinates | None | Decisions identify actual participants; gaps and immutable baseline recorded | Partial: decisions/baseline captured; sources/owners/thresholds open |
| W1 — Discussion contracts/extraction | Separate endpoint schemas, source/author/claim IDs, comment classification and Jev adapters | App/Model | W0 semantic/API decisions | Schema/export parity, attribution/overflow tests, real-provider feasibility result | Implemented locally; independent extraction quality open |
| W2 — Shared factual processing | Reusable verification unit, common time/vintage/budgets, exact-spec reuse and preserved facts | App/Model | W1 | Single-person regression parity, collision/cancellation/partial-error tests | Implemented locally; hosted operations pending |
| W3 — Live discussion UI | Real input/API state, classification and source review, selected evidence and edit invalidation | App/Model | W1; integrate W2 | Desktop browser workflows with real API; no implicit demo fallback | Implemented locally; real example and browser evidence |
| W4 — Cases and arbiter | Two case-building roles, shared evidence registry/guards, arbiter analysis and degraded states | App/Model | W1–W2; D4–D5 | Groundedness/reference checks, failures preserve facts, both-side handling | Implemented and bounded review; independent quality open |
| W5 — ERE improvement | Method decision, snapshot/replay, temporal evaluator, candidate/artifact integration and parity | App/Model; Ops for cloud execution | W0 method/data gates | Predeclared improvement evaluation, scientific tests, recoverable bundle and truthful capabilities | Open: no new temporal/predictive ERE improvement |
| W6 — Jev/golden audit | Routing inventory, graph-aware evaluator, independently reviewed discussion data and denominators | App/Model | W0; W1 schema | Test-lane separation, no label leakage, versioned per-stage evaluation | Partial: 40-case frozen candidate/protocol/scorer created; independent review/oracles/run open |
| W7 — GenAI evaluation and defenses | Rubric, refusal-training feasibility/implementation, judge validation, adversarial tests and permission checks | App/Model; Ops for IAM | W0, W4 interfaces; W6 data | Before/after training evidence or explicit unmet scope; validated judge and independent guards | Partial: guards/review; refusal training/judge validation open |
| W8 — Observability | Three-layer signals, correlated versions, measured baselines, dashboards/alerts and response runbook | Ops + App/Model instrumentation | W0; follows W1–W7 | Injected breaches/recovery visible; quality claims use labels and applicable metrics | Partial: instrumentation/definitions; measured quality alerts open |
| W9 — Tests and CI | Lecture/test matrix, coverage collection/floors, lint, reports, real candidate/failure runs | App/Model + Ops workflow support | Early baseline in parallel; integrate all packages | Candidate-SHA checks and artifacts, honest denominator, failure/release policy demonstrated | Core CI/coverage delivered; lecture/lint/enforcement audits open |
| W10 — Environments/release operation | Config/secret/data parity, single-command profile, clean-environment reproduction, promotion/rollback | Ops; App/Model supplies artifacts/interfaces | W0 inventory; final W4–W5/W9 identities | Sanitized parity manifest, reproducible startup and isolated rollback receipts | Partial: local startup/artifacts; clean-machine/cloud rollback open |
| W11 — Design/demo/submission | Updated design package, mockups/diagrams/API map, evidence index, slides and submission identity | All | Integrated candidate and acceptance gates | Consistent documents, real demonstration, rehearsal, recorded submission outcome | Partial: docs/demo; final design/deck/rehearsal/submission open |

Handoff from App/Model to Ops: locked code, resource budgets, contract/schema hashes, model/data manifests, immutable artifacts, test/example inputs, expected failure behavior and smoke commands. Handoff back: actual image/run identities, auth/invocation instructions, sanitized config, logs/metrics, recovery procedure and executed results.

Critical path: **W0 → W1 → W2 → W3/W4 → integrated W6/W7 evaluation → W9/W10 release checks → W11**. W5 research, W8 instrumentation and W9 baseline work run in parallel. Do not block all engineering on an unresolved forecasting method; do not ship claims about that method before its scientific gate passes.

### 11.2 Original proposed calendar (not an execution record)

Dates below are working targets in Asia/Jerusalem; the official submission cutoff above remains ET. No task is marked complete because its target date arrives. Confirm the TF meeting date rather than assuming it coincides with submission.

| Dates | Intended checkpoint |
|---|---|
| Nov 16–17 | W0: decisions, provider feasibility, lecture/mockup sources, baseline/routing/config audit; start coverage and monitoring inventory |
| Nov 18–20 | W1 contracts/classification and W2 reusable core; W3 UI shell; W5 ERE protocol/prototype; W6 data/reviewer protocol; establish CI coverage baseline |
| Nov 21–23 | End-to-end factual discussion slice; W4 case-builder/arbiter integration; W7 guards/refusal experiment and judge development; W8 instrumentation and W10 parity fixes |
| Nov 24–26 | Frozen semantic/ERE acceptance runs; fixed-input serving comparisons; CI and alert failure tests; auth, cost/latency and environment rehearsal |
| Nov 27–28 | Second-environment startup, complete real discussion demonstration, artifact recovery and isolated promotion/rollback; close major defects |
| Nov 29–30 | Candidate freeze, affected rechecks, final reports/design/screenshots/slides; team rehearsal and repository navigation |
| Dec 1 | Verify exact final commit/check evidence, publish the intended submission branch and record Canvas receipt before the cutoff; retain contingency time |

Confirm refusal-training access by Nov 18 and bounded ERE method/data decisions by Nov 20. If either cannot be met, make an explicit product/model/scope decision then. Do not silently omit a user requirement or manufacture a successful research outcome to meet the calendar.

<a id="artifacts"></a>
## 12. Design documents, demonstration and submission

### 12.1 Proposed artifact register

This is the original planned artifact register. Implemented content may live under different filenames; [the current artifact mapping](STATUS_MS4.md#where-the-planned-documents-are-covered) distinguishes existing coverage from actual remaining deliverables. Do not create empty files to imply completion.

| Proposed artifact | Required content or purpose |
|---|---|
| `docs/milestones/ms4/APPLICATION_DESIGN.md` | Final implemented architecture and UI flow; clearly distinguish any retained proposal |
| `docs/milestones/ms4/documents/DECISIONS.md` | D1–D11 outcomes, authority, rationale, unresolved items and dates |
| `docs/milestones/ms4/ERE_DECISION.md` | Scientific question, data/splits/baselines, improvement and promotion policy |
| `docs/milestones/ms4/EVALUATION_PROTOCOL.md` | Frozen data/rubrics/thresholds, modes, denominators and provenance |
| `docs/milestones/ms4/JEV_EVALUATION_AUDIT.md` | Single/Multi-Claim entrypoints, decomposition/retrieval/citation/aggregation audit |
| `docs/milestones/ms4/JUDGE_VALIDATION.md` | Human references, judge tests, disagreements and accepted limitations |
| `docs/milestones/ms4/MONITORING_SPEC.md` | Signal definitions, applicability, baselines, thresholds and tested response |
| `docs/milestones/ms4/TEST_MATRIX.md` | Requirement/lecture-to-test/CI traceability and unresolved coverage |
| `docs/milestones/ms4/ENVIRONMENT_PARITY.md` | Sanitized environment differences, release identity, skew checks and rollback |
| `docs/milestones/ms4/evidence/<dated-run>/README.md` | Small run receipts, summaries, manifest, screenshots and links to bulk artifacts |
| `docs/milestones/ms4/presentation/` | Final slides and speaker/repository-navigation notes |
| `docs/milestones/ms4/SUBMISSION.md` | Full source commit, branch, check/run identities, actual receipt and unresolved limitations |

Choose artifact storage/retention before large runs. Keep compact reviewed evidence in Git; keep bulk histories/checkpoints outside Git with immutable hashes, access instructions and independently tested recovery. Redact secrets and private discussion content. Data-registry updates must describe deliberate new evidence without altering frozen labels or historical hashes.

The design document should consolidate existing material rather than duplicate stale architecture. Preserve the provenance of earlier mockups; if no authoritative original can be located, record that gap and seek a course-appropriate resolution. The diagrams in this plan are proposals and become final design evidence only after reconciliation with delivered code.

Update current component guides, startup commands, contracts, test documentation and tracker as behavior ships. Keep historical MS2/MS3 evidence, audit observations and earlier method decisions intact.

### 12.2 Integrated demonstration

Prepare one reproducible discussion containing a main argument and a bounded mix of:

- A supporting factual statement and a refuting or conflicting factual statement.
- An opinion containing a checkable fact, an inflammatory factual comment, and irrelevant or ambiguous material across the case set.
- Duplicate/quoted material demonstrating attribution and non-duplication.
- A compatible ERE relationship in at least one recorded example, plus an incompatible-profile control.
- Both organized cases and arbiter analysis with inspectable evidence.

The complete acceptance suite must cover all these cases; the live presentation can use a smaller representative example within the accepted runtime bounds. Do not cram every edge case into one input and exceed the profile.

Capture a real browser → API → Jev/RAG/FRED → applicable ERE → case-builder/arbiter run, including exact source/config/artifact identities, results, timing and correlated sanitized logs. Separately capture an injected dependency or invalid-output case proving facts survive optional-stage failure. Label recorded-provider demonstrations as replay, and live runs as live; preserve both as distinct evidence.

### 12.3 Presentation and delivery procedure

Prepare the required **15-minute team presentation plus Q&A**. A proposed allocation is 2 minutes for the problem/scope, 4 for the live flow, 3 for architecture/contracts, 3 for ERE/evaluation/guards, 2 for CI/monitoring/parity and 1 for limits/next steps. Rehearse within time and prepare a clearly labeled recorded fallback.

Every member should be able to navigate the API, contracts, ML, frontend, tests and infrastructure, explain a failure path and distinguish measured results from proposals. Rehearsal records are separate from review approval.

At delivery, freeze the candidate, verify relevant checks against its exact SHA, and publish the intended branch without disturbing historical submission branches. Record the full hash and actual Canvas confirmation separately. A push, successful workflow or deployed service is not a submission receipt.

<a id="acceptance"></a>
## 13. Acceptance gates and evidence

| Gate | Pass condition | Evidence owner | Current status |
|---|---|---|---|
| G0 — Scope and feasibility | D1–D7 have actionable choices; lecture/mockup/runtime gaps have named owners; no unverified provider capability is assumed | App/Model + Ops | Partial |
| G1 — Contracts and protocol | Compatible schemas/IDs/budgets fixed; acceptance data, thresholds and coverage denominator frozen before final evaluation | App/Model; independent reviewer recorded | Partial: independent acceptance protocol open |
| G2 — Factual discussion slice | Real discussion route/UI works; source attribution and existing single-person regression preserved; shared budgets and failure semantics tested | App/Model | Passed for tested local scope |
| G3 — Generated cases and arbiter | Two separate case-building roles use the same evidence; independent evidence/permission checks pass; semantic/judge/refusal results and limitations recorded | App/Model + Ops auth review | Partial: local preview, not independent/judge/refusal acceptance |
| G4 — ERE | Declared improvement measured; leakage checks/parity/artifacts validated; unsupported or failed candidates are not promoted | App/Model; Ops recovery handoff | Open: new ERE improvement unmeasured |
| G5 — Operational and CI | Current candidate reports, three-layer injections/recovery, environment parity, clean startup and rollback recorded | Ops + App/Model | Partial: CI passed; operations/parity/rollback gaps |
| G6 — Release package | Design/demo/evidence reflect the same candidate; required deliverables reconciled; team rehearsal and actual submission identity recorded | All | Open: submission/rehearsal incomplete |

Each gate records pass/fail/pending, exact code/data/runtime identity, timestamp, executed command, result, reviewer where relevant, and remaining limitations. Do not mark a gate passed from a template, fixture alone or this plan.

### Original full-acceptance checklist

Unchecked items below retain the original broad acceptance scope; use the current
W/G status columns and [gap review](STATUS_MS4.md), not checkbox count, to assess progress.

- [ ] All collected requirements map to an implemented artifact, a measured validation, or an explicit unresolved/scope-change record.
- [ ] Current single-person and new discussion flows pass their applicable regression/semantic tests.
- [ ] Claim/comment IDs, source spans and citations retain ownership across extraction, verification, ERE and synthesis.
- [ ] Generated output never overrides factual results or represents in-sample context as causal proof.
- [ ] Golden evaluation separates historical parser replay, current Jev, graph-aware scoring and live provider outcomes.
- [ ] ERE data/splits/transforms/baselines and improvement claims have reproducible evidence.
- [ ] Guardrail layers, refusal-training outcome and judge validation are independently documented.
- [ ] Monitoring detects known data/model/system faults and recovery with valid denominators.
- [ ] CI reports, numerical coverage, code-quality checks and intentional-failure evidence are tied to the final candidate.
- [ ] Development/deployed differences, secrets/IAM boundaries, artifact recovery, startup and rollback are audited.
- [ ] Current design, source-linked UI evidence, test guide, presentation and submission records agree.
- [ ] No teammate approval, course acceptance, cloud health or submitted hash is inferred from an unrelated artifact.

### Existing commands to reuse

These commands already exist; they are reference entrypoints, not evidence that they were executed for this plan. Follow the [test guide](../../../../tests/README.md) and component locks. New discussion/coverage/evaluation commands must be implemented and documented before they are advertised as runnable.

~~~powershell
git status --short --branch
python scripts/check_data_integrity.py
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm rag-tests
docker compose --profile test run --build --rm ml-tests
docker compose --profile test run --build --rm ere-tests
docker build --target ere-tests -f ml/Dockerfile -t antagonist-ere-tests .
docker run --rm --network none antagonist-ere-tests
~~~

Frontend validation uses `npm ci` and `npm run check` in `apps/web`, plus the pinned browser and isolated integration commands in its guide. Source-only planning validation is limited to Markdown/link/scope review; it does not require running the application or changing provider data.

<a id="risks"></a>
## 14. Risks and scope decisions

| Risk | Early response and release consequence |
|---|---|
| Jev cannot provide the required case-generation interface | Prove D5 with a small real-provider experiment; choose a suitable provider or structured generation design, preserving evaluation obligations |
| Discussion multiplies latency/cost | Shared budgets, conservative measured limits and exact-spec reuse; revise supported profile or explicitly design jobs before promising scale |
| Single-claim labels are used to grade multi-claim reasoning | Separate graph-aware evaluator and denominators; prohibit whole-argument truth by majority vote |
| ERE backtest leaks future transforms or revised releases | Train-only selection, fixed origin/availability policy and honest vintage labeling; block unsupported performance claims |
| Candidate ERE shows no improvement | Report the result and retain the valid baseline; record unmet target or an explicitly approved alternative improvement |
| Refusal-training access or judge reliability is inadequate | Resolve feasibility early; maintain independent guards/review and record the incomplete requirement rather than relabeling prompting as training |
| Local/cloud settings diverge | Versioned parity manifest, fixed-input replay and matching image/artifact identities; qualify environment-specific results |
| Alerting uses unlabeled quality proxies as accuracy | Label collection and metric applicability checks; distinguish proxy alarms from measured degradation |
| Original mockups or lecture sources are unavailable | Record exact missing sources and responsible follow-up; do not invent traceability or silently declare rubric compliance |
| Time/availability is insufficient | Protect a bounded complete discussion slice and required engineering evidence; reduce breadth only through a recorded scope decision, never silently delete Harel's requirements |

Priority order is dependency-driven: establish trustworthy contracts and factual reuse, deliver the discussion slice, add validated synthesis, and complete model/operational evidence in parallel. Expansion to many topics, large discussion sizes, extra providers or automated debate rounds waits until this bounded release is demonstrated.

**Completion definition:** MS4 work is complete only when the accepted scope, course deliverables and Harel's added requirements have corresponding executed evidence or explicitly accepted scope changes, and the actual delivery record is captured. This document is the plan for reaching that state.





