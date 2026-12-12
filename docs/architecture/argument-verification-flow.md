# Argument verification: implemented flow

**December 12 reliability update:** the shared executor
requests twenty metadata candidates while retaining exact-ID supplements and the
existing five-candidate reranker scoring window. Derived year-over-year percentages
use percentage units, independent of native thousands/millions scaling; contradictory
derived-rate scaling is withheld. Explicit incomplete/uncertain extraction or
overflow keeps Claim/Discussion results partial, including after recovery, without
discarding completed factual checks. Ordinary `partial` graph status and an
uncertified completeness flag alone do not imply an omitted claim. Recovery still
does not generally add missing Discussion propositions.

Final prompts receive each source's extraction coverage, uncertainties and existing
vintage warnings. They distinguish evidence about current revised observations from
the truth of an original release, without reconstructing historical releases or
assuming revisions caused a discrepancy. Structured argument logs identify the
last reached stage, outcome code, candidate count, versions and durations without
raw request text. No public contract, threshold, factual gate or ERE model changes.

**December 12 follow-up:** known grounding blockers now produce
specific clarification text from recorded issue details. The Jev question/compiler
path (`jev-separated-layers-v3-bounded-ranges`) connects highest/lowest statements to
the existing range verifier. This is a whole-interval check, never an endpoint
substitute. It requires one unscaled measure, two source-resolved dates, clear
boundary inclusion and tie semantics, and 2–120 monthly or quarterly observations.
An explicitly excluded start advances one observation; bare `since` is unresolved.
Ordinary extrema permit ties; explicit strict records do not. Year-over-year readings
include prior-year observations for every month. Missing years, ambiguous measures,
unbounded records and unsupported continuous paths remain unresolved. Non-range
questions, the 0.65 grounding threshold, retry count and public schemas are unchanged.
The small prompt-deduplication experiment did not meet its acceptance gate and was
not adopted. See the [release validation record](../milestones/ms4/documents/SURGICAL_RELIABILITY_RELEASE_2026-12-12.md).

**Phase 6 addition:** after the existing factual gate, `ERE_MODEL_CONTEXT=true`
selects the v3 mapper using each actual verified check's series. Jointly asserted
premises may yield up to three distinct predictors; repeated series are deduplicated
without losing premise IDs. Source boundaries, historical eligibility and all-of
gates remain mandatory. The separate model history is never the two claim dates.
The optional model estimate does not change `assessment_status=not_assessed` or
factual results. See [Phase 6](../milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md).

**Current implementation · reconciled November 12, 2026 · contract 0.10.0.** One person submits
an argument through **Single claim**. It may contain zero to six extracted
statements. The separate [Discussion Live workflow](discussion-verification-flow.md)
reuses this executor for each eligible source. The input screen no longer offers the demo tabs.

0. When authentication is enabled, the browser signs in with Google through
   Firebase and sends its ID token to the API. The API enforces token verification
   and an email allowlist. Local unauthenticated operation is a separate
   configuration, not evidence that the hosted API is public.
1. The API captures one reference date/time zone. Backend-only Jev 1.14.0 calls
   count statements, select verbatim source spans, identify context and represent
   the speaker's asserted relationships. The source selection limit is 240 tokens;
   overflow is explicit, never a silently truncated argument.
2. For an asserted, non-negated historical numerical statement, Jev resolves
   inherited subjects/dates from source-linked spans. Hypothetical, alternative,
   forecast and non-numerical statements remain visible without factual fetching.
3. RAG searches the pinned 1,000-series metadata catalog and uses the existing
   trained reranker. Explicit IDs and reviewed metric definitions supplement the
   candidates through actual indexed lookups. Retrieval relevance is not truth.
4. Sequential Jev source/calculation questions populate each statement's meaning.
   The deterministic compiler builds the existing `ClaimSpec`; it validates
   dates, units, definitions, candidate membership and confidence before fetching.
   Ambiguity remains a clarification request. Negation is not silently reversed.
   As of November 19, explicit `last month` is a bounded candidate anchored to
   the captured local reference date. Its original phrase and resolved month
   boundaries remain inspectable; unsupported relative phrases are not guessed.
   See [integration evidence](../milestones/ms4/evidence/relative-month-integration-2026-11-19/README.md).
5. The existing FRED observation client fetches only required points. Each
   production analysis requests a shared current vintage dated in FRED's time zone
   (America/Chicago; a UTC date can be ahead of FRED's "today" and is rejected),
   with a 256-request acquisition bound. User reference dates anchor interpretation, not historical
   first releases. Missing values and incompatible vintages remain unresolved.
6. The unchanged deterministic verifiers calculate each eligible statement's
   result. A refuted claim does not stop the other claims. Per-claim dependency
   errors preserve successful results; total dependency failure returns 503.
7. A separate factual gate checks each supported positive `all_of` relationship.
   A refuted required premise or factual conclusion fails that argument as stated;
   it does not overwrite the conclusion's independent verdict. Missing evidence or
   uncertain extraction blocks the gate. OR, conditional and negated relationships
   remain explicitly unsupported for assessment.
8. After a passed factual gate, a pure adapter checks whether the exact verified
   metrics match the optional ERE profile. A matching request retrieves the frozen
   in-sample predictor-selection report; other metrics or structures receive an
   explicit unsupported state. The optional service has one shared ten-second
   stage budget and cannot discard or change completed factual results.
9. The relationship card summarizes a completed historical model fit. The
   statistical context panel diagrams the inputs and output, with the fitted
   sample and per-input direction where available. Model details holds the
   comparison to the claim when a signed fit is available. The relationship
   info button explains the factual gate and interpretation limits.
   The API retains `assessment_status=not_assessed` for the stated inference.

## Workflow diagram

```mermaid
flowchart TD
    A[One person submits an argument] --> B[Jev extracts subclaims and asserted links]
    B --> C[For each eligible subclaim: resolve dates and subject]
    C --> D[RAG and reranker select series candidates]
    D --> E[Jev fills the schema; compiler validates it]
    E --> F[FRED fetches required observations]
    F --> G[Deterministic calculations and individual verdicts]
    G --> H[Check factual prerequisites for each relationship]
    H --> I[UI: original argument, subclaim results, evidence and gate]
    B --> J[Unclear or unsupported statements stay visible]
    E --> J
    J --> I
    H -->|All required facts supported| K[Check eligibility for the configured ERE mode]
    K -->|Eligible and configured| L[Get in-sample context: frozen report or on-demand fit]
    K -->|Unsupported or unavailable| M[Explicit context status]
    L --> N[Separate statistical context and limitations]
    L -->|Error or timeout| M
    N --> I
    M --> I
```

A failed factual prerequisite does not change another subclaim's own verdict.
Passing the gate does not establish that an asserted causal explanation is true.

## ERE eligibility and interpretation

With `ERE_ON_DEMAND=true`, an asserted historical premise and conclusion with
passed factual checks and two distinct grounded FRED series can request a
fresh fit. The service uses its default window (January 2000 through the latest
complete period, subject to common coverage) rather than the dates in those
checks. It returns `ere_live` instead of the frozen report envelope.

The initial profile supports one asserted premise and one conclusion. The premise
must verify an explicit percentage change of `CPIAUCSL` between adjacent months;
the conclusion must compare `UNRATE` levels between two ordered months. Each check
must have exactly one series, level input and scale one, with
no second metric, magnitude conversion or daily qualifier. This maps the CPI
change to `monthly_percentage_change`; it does not rename ordinary year-over-year
inflation or infer a different metric from the argument's words. Alternative
series, multi-premise links and other metric definitions are unsupported. Either
rise or decline predicates can use this signed metric; ERE still does not assess
the direction of the asserted relationship.

The request's month-start window includes every period in both checks and must
fit inside the frozen report's sample. The result describes that **full fitted
sample**, not a new fit or a test of the requested subperiod. It shows selected
lags, BIC selection history, controls, retained predictors and run/snapshot/report
identities. Predictor retention is in-sample model-selection context. Causation
is not established; effect direction and forecast uncertainty are not assessed.
Broader coverage, held-out forecasts and causal assessment remain future work.

## UI and contracts

The original submission stays in one parent panel. Each subclaim has its own
status and evidence action. Selecting C2 opens C2's interpretation, observations,
calculation and provenance. For one link between two claims, the original
argument branches into both claim cards and the extracted link sits between
those cards. Larger arguments show every claim once and identify the premises
and conclusion on each link. The evidence drawer also shows any inherited
context. Relationship popovers explain the factual gate and model limitations.
Editing the parent hides its old results and reruns the full
analysis. Canceling an edit restores the original result.

Each relationship also shows **Statistical context**. A completed diagnostic has
a **Model details** disclosure for the fitted window, transformations, controls,
comparison to the claim where available, selection history, limitations and
reproducibility IDs. Unsupported, unavailable,
blocked and error states explain why no statistical conclusion is available while
leaving every individual claim's own factual result visible.

`AnalysisResponse.argument`, `executions` and `relationships` link stable statement
IDs to `claim_results`. No-result inputs have empty results, never dummy claims.
Python validators and frontend guards check IDs, source spans, result ownership
and factual-gate consistency. Optional `ere_request`/`ere_response` envelopes must
match the actual claims, graph references, metrics and claim window. Completed
frozen reports must cover that window. On-demand context is validated against
the directed pair and its own fitted sample, not against the claim dates.
Schema exports and generated frontend types move
together. Historical one-result and 0.9.0 fixtures remain readable by Python;
the current browser expects a coordinated 0.10.0 API.

## Implementation locations

| Responsibility | Location |
| --- | --- |
| Shared graph/result contracts and exact ERE mapping | `packages/contracts/src/antagonist_contracts/{argument,models,ere,ere_mapping}.py` |
| Prompts, source extraction/context, typed compilation | `ml/src/antagonist_ml/inference/{argument_extraction,argument_prompts,argument_context,jev_questions,jev_grounding,grounding_compiler}.py` |
| Source components and explicit IDs | `ml/src/antagonist_ml/inference/{model_extraction,literal_dates,explicit_ids}.py` |
| Backend provider | `services/api/src/antagonist_api/extraction/jev_client.py` |
| Orchestration and factual gate | `services/api/src/antagonist_api/orchestration/{argument_pipeline,argument_gate}.py` |
| Optional ERE adapter and client | `services/api/src/antagonist_api/orchestration/ere_adapter.py`; `services/api/src/antagonist_api/ere_client.py` |
| Frozen report service and offline selection | `services/ere/`; `ml/src/antagonist_ml/ere/` |
| Metadata and numbers | Existing `retrieval.py`, `observations.py`, `verification/` |
| Browser view | `apps/web/features/workspace/{ArgumentWorkspace,ERERelationshipEvidence}.tsx`; existing `LiveClaimReview.tsx` evidence inspector |

## Operations and retirement

Set `JEV_API_KEY` and `FRED_API_KEY` on the backend; Compose loads them from the
root `.env`. No browser key or experiment import is needed. Missing Jev credentials
produce an explicit dependency failure. There is **no regex-grounding fallback**.
Harel requested its removal after the initial plan proposed a flag-off fallback.

ERE is optional. For v3, start the Compose `ere` profile with
`ERE_API_URL=http://ere:8003`, `ERE_MODEL_CONTEXT=true` and `FRED_API_KEY`.
V3 takes priority over the single-predictor `ERE_ON_DEMAND` mode. Both modes
fetch fresh FRED histories. Frozen v1 reads a verified bundle. Leaving the URL
blank preserves factual verification. See [service setup](../../services/ere/README.md).

The previous grammar, compositional text parser and single-result orchestrator
were removed from runtime packages. Their reference copies under `tests/reference/`
exist only for historical numerical/behavior regression comparisons. The
calendar helpers, catalog policy and deterministic numerical verification remain
production responsibilities. Historical experiments require their original checkout
for exact reproduction; they are not rewritten to depend on the new runtime.

Jev has three concurrent sessions, at most 64 calls per analysis, bounded HTTP
reads and no automatic inference retries. Cancellation stops subsequent calls;
an already-running provider request can finish up to its timeout. Retrieval
and FRED acquisition check cancellation/deadlines between requests; the FRED
current-only retry counts against the same acquisition budget. API analysis
has a 310-second overall deadline; browser/proxy allow 330 seconds. Liveness
makes no external calls; readiness runs a small live example, including Jev.
Logs identify stages/model versions, timing and token usage without raw input or keys.
ERE calls share at most ten seconds across relationships, within the remaining
analysis budget; identical metric/profile/window requests reuse one response
within the analysis with validated relationship IDs. Service errors, malformed
responses, deadlines and cancellation become ERE status records without changing
factual results. ERE availability is not a prerequisite for core factual readiness.

Pam: provision both secrets, validate outbound Jev/RAG/FRED connectivity, monitor
cost/latency/abstentions, and deploy API/frontend together. Rollback means reverting
the release; a disabled Jev provider does not reactivate the old grounder.
The [November 11 cloud record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
documents Firebase Hosting/sign-in, Cloud Run services, a live factual request,
correlated logs and a successful Vertex ERE snapshot/selection/validation run.
It does not include a cloud ERE diagnostic request. Cloud MiniLM reranking is off;
W&B/Vertex MiniLM training and held-out evaluation remain unfinished. See
[current deployment boundaries](current-technical-architecture.md#cloud-deployment).

See [ERE application integration evidence](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md),
[earlier argument integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md)
and [tests](../../tests/README.md). Selected smoke success is not a claim of perfect
extraction accuracy or a new independent holdout score.
