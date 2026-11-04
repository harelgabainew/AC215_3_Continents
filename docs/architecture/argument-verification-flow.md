# Argument verification: implemented flow

**Current implementation · November 4, 2026 · contract 0.9.0.** One person submits
an argument through **Single claim**. It may contain zero to six extracted
statements. Multi-person discussion and screenshots remain demo experiences.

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
5. The existing FRED observation client fetches only required points. Each
   production analysis requests a shared current UTC vintage, with a 256-request
   acquisition bound. User reference dates anchor interpretation, not historical
   first releases. Missing values and incompatible vintages remain unresolved.
6. The unchanged deterministic verifiers calculate each eligible statement's
   result. A refuted claim does not stop the other claims. Per-claim dependency
   errors preserve successful results; total dependency failure returns 503.
7. A separate factual gate checks each supported positive `all_of` relationship.
   A refuted required premise or factual conclusion fails that argument as stated;
   it does not overwrite the conclusion's independent verdict. Missing evidence or
   uncertain extraction blocks the gate. OR, conditional and negated relationships
   remain explicitly unsupported for assessment.
8. ERE is **not implemented**. Even when every required claim is supported, the
   relationship remains `not_assessed`. No claim of causation or logical validity
   follows from factual support, correlation or predictive improvement alone.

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
    H -. All required facts supported .-> K[ERE relationship assessment: future work]
```

A failed factual prerequisite does not change another subclaim's own verdict.
Passing the gate does not establish that an asserted causal explanation is true.

## UI and contracts

The original submission stays in one parent panel. Each subclaim has its own
status and evidence action. Selecting C2 opens C2's interpretation, observations,
calculation and provenance. The evidence map distinguishes source evidence from
asserted links. Editing the parent hides its old results and reruns the full
analysis; canceling an edit restores the unchanged original result.

`AnalysisResponse.argument`, `executions` and `relationships` link stable statement
IDs to `claim_results`. No-result inputs have empty results, never dummy claims.
Python validators and frontend guards check IDs, source spans, result ownership
and factual-gate consistency. Schema exports and generated frontend types move
together. Historical one-result fixtures remain testable under the new schema.

## Implementation locations

| Responsibility | Location |
| --- | --- |
| Shared graph/result contracts | `packages/contracts/src/antagonist_contracts/{argument,models}.py` |
| Prompts, source extraction/context, typed compilation | `ml/src/antagonist_ml/inference/{argument_extraction,argument_prompts,argument_context,jev_questions,jev_grounding,grounding_compiler}.py` |
| Source components and explicit IDs | `ml/src/antagonist_ml/inference/{model_extraction,literal_dates,explicit_ids}.py` |
| Backend provider | `services/api/src/antagonist_api/extraction/jev_client.py` |
| Orchestration and factual gate | `services/api/src/antagonist_api/orchestration/{argument_pipeline,argument_gate}.py` |
| Metadata and numbers | Existing `retrieval.py`, `observations.py`, `verification/` |
| Browser view | `apps/web/features/workspace/ArgumentWorkspace.tsx`; existing `LiveClaimReview.tsx` evidence inspector |

## Operations and retirement

Set `JEV_API_KEY` and `FRED_API_KEY` on the backend; Compose loads them from the
root `.env`. No browser key or experiment import is needed. Missing Jev credentials
produce an explicit dependency failure. There is **no regex-grounding fallback**.
Harel requested its removal after the initial plan proposed a flag-off fallback.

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

Pam: provision both secrets, validate outbound Jev/RAG/FRED connectivity, monitor
cost/latency/abstentions, and deploy API/frontend together. Rollback means reverting
the release; a disabled Jev provider does not reactivate the old grounder. Cloud
hosting, ERE training and ERE deployment remain separate unfinished MS3 work.

See [integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md)
and [tests](../../tests/README.md). Selected smoke success is not a claim of perfect
extraction accuracy or a new independent holdout score.
