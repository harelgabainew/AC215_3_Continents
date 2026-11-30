# Argument verification: implemented flow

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
9. The UI displays statistical context separately from the factual gate. The
   relationship remains `not_assessed`, including when report retrieval completes.
   No claim of causation or logical validity follows from factual support,
   predictor retention, correlation or predictive improvement alone.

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
    H -->|All required facts supported| K[Check ERE eligibility]
    K -->|Eligible and configured| L[Fit in-sample context on demand]
    K -->|Unsupported or unavailable| M[Explicit context status]
    L --> N[Separate statistical context and limitations]
    L -->|Error or timeout| M
    N --> I
    M --> I
```

A failed factual prerequisite does not change another subclaim's own verdict.
Passing the gate does not establish that an asserted causal explanation is true.

## ERE eligibility and interpretation

Jointly asserted premises ("A and B therefore C") and one non-predictive
conclusion with passed factual checks, each grounded to a single FRED series,
request a fresh fit (`ere_live`). The premise series are the explanatory series
(premises checking the same series count once; at most three) and the conclusion
series is the target, which no premise may share. All of them enter one model
together; the result reports which premise series survive selection. Alternative
series, a right-hand metric and either/or premises are unsupported. The service
adds five monthly controls and uses its
default window (January 2000 through the latest complete period, subject to
common coverage) rather than the dates in the checks; the claims' transforms and
rise/decline predicates do not change the request.

The result describes that **full fitted sample**, not a test of the claim's
period. For each premise series it reports whether it stays in the final model
and, if so, its long-run direction (the sign of its summed lag coefficients,
adjusted for the target's own lags), plus the final equation, fitted sample and
data vintage. This is in-sample model-selection context. Causation is not established; effect
direction and forecast uncertainty are not assessed. Held-out forecasts and
causal assessment remain future work. The frozen-report profile (adjacent-month
CPI change to UNRATE level) was removed on November 30, 2026.

## UI and contracts

The original submission stays in one parent panel. Each subclaim has its own
status and evidence action. Selecting C2 opens C2's interpretation, observations,
calculation and provenance. The evidence map distinguishes source evidence from
asserted links. Editing the parent hides its old results and reruns the full
analysis; canceling an edit restores the unchanged original result.

Each relationship also shows **Statistical context**. A completed fit shows one
"Pattern found" or "No pattern found" line per premise series, with the long-run
direction of a kept series, and a disclosure with the final equation, long-run
effects, fitted window and data vintage. Unsupported, unavailable, blocked and
error states explain why no statistical conclusion is available while leaving
every individual claim's own factual result visible.

`AnalysisResponse.argument`, `executions` and `relationships` link stable statement
IDs to `claim_results`. No-result inputs have empty results, never dummy claims.
Python validators and frontend guards check IDs, source spans, result ownership
and factual-gate consistency. An optional `ere_live` record must match the actual
claims and graph references; its fit is validated against the directed pair and
its own fitted sample, not against the claim dates.
Schema exports and generated frontend types move
together. Historical one-result and 0.9.0 fixtures remain readable by Python;
the current browser expects a coordinated 0.10.0 API.

## Implementation locations

| Responsibility | Location |
| --- | --- |
| Shared graph/result contracts and ERE series mapping | `packages/contracts/src/antagonist_contracts/{argument,models,ere,ere_mapping}.py` |
| Prompts, source extraction/context, typed compilation | `ml/src/antagonist_ml/inference/{argument_extraction,argument_prompts,argument_context,jev_questions,jev_grounding,grounding_compiler}.py` |
| Source components and explicit IDs | `ml/src/antagonist_ml/inference/{model_extraction,literal_dates,explicit_ids}.py` |
| Backend provider | `services/api/src/antagonist_api/extraction/jev_client.py` |
| Orchestration and factual gate | `services/api/src/antagonist_api/orchestration/{argument_pipeline,argument_gate}.py` |
| Optional ERE adapter and client | `services/api/src/antagonist_api/orchestration/ere_adapter.py`; `services/api/src/antagonist_api/ere_client.py` |
| On-demand ERE service and fitting | `services/ere/`; `ml/src/antagonist_ml/ere/` |
| Metadata and numbers | Existing `retrieval.py`, `observations.py`, `verification/` |
| Browser view | `apps/web/features/workspace/{ArgumentWorkspace,ERERelationshipEvidence}.tsx`; existing `LiveClaimReview.tsx` evidence inspector |

## Operations and retirement

Set `JEV_API_KEY` and `FRED_API_KEY` on the backend; Compose loads them from the
root `.env`. No browser key or experiment import is needed. Missing Jev credentials
produce an explicit dependency failure. There is **no regex-grounding fallback**.
Harel requested its removal after the initial plan proposed a flag-off fallback.

ERE is optional. Set `ERE_API_URL=http://ere:8003` and start the Compose `ere`
profile; the service needs `FRED_API_KEY`. Leaving the URL blank preserves factual
verification and reports ERE as unavailable for eligible requests. The service is
internal, fetches FRED for each fit and never calls Jev. See
[service setup](../../services/ere/README.md).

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
