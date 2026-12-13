# Shared argument verification

Claim and Discussion use the same executor for each eligible person's text. The input, extracted statements, individual checks and relationships remain distinct in the [analysis contract](../../packages/contracts/README.md#argument-contract-0100).

## From statement to receipt

1. **Extract.** Jev identifies the speaker’s assertions, spans, context and links. The [decision policy](../engineering/ms4-review-safeguards.md) uses a configurable selected-choice floor, default `0.65`. Uncertain type, assertion mode or negation stops the affected check before retrieval. Opinions, forecasts and unsupported alternatives do not receive historical verdicts.
2. **Retrieve.** The executor requests 20 metadata candidates. Exact identifiers receive additional protection. The reranker scores a five-candidate window. The [RAG guide](../../services/rag_api/README.md) explains the compatible document representation and ordering modes.
3. **Ground.** Typed choices bind the series, frequency, dates, units and operation. The compiler checks whether the requested transformation is supported. If required information remains ambiguous, the result identifies the missing detail.
4. **Calculate.** Retrieve the dated observations from FRED and calculate each eligible result independently. A derived rate uses percentage units even when the native series uses thousands or millions. Invalid scaling blocks the calculation.
5. **Evaluate the link.** The factual gate checks the required facts of a supported positive `all_of` relationship. Missing evidence blocks the gate. A refuted prerequisite can fail the argument as stated while leaving another statement’s verdict intact. Conditional, disjunctive or negated relationships have explicit limits.

Incomplete extraction, uncertainty and overflow remain visible after recovery. A graph labelled `partial` alone does not identify a missing claim. Reports receive coverage, unresolved interpretations and vintage warnings. Log records use stage names, codes, durations and counts without raw input.

## Range checks

A highest or lowest claim requires one eligible unscaled measure, two resolved dates, explicit boundary and tie semantics, and 2–120 monthly or quarterly observations. The verifier checks the whole interval. Excluding the start advances one observation. Bare “since” leaves the boundary ambiguous. Strict records exclude ties. Year-over-year comparisons require prior-year values for every relevant observation. A comparison of the two endpoints cannot establish an interval maximum.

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

## ERE eligibility and interpretation

A passed factual gate permits an eligibility check. With `ERE_MODEL_CONTEXT=true` the v3 adapter maps the actual verified series to a historical target and up to three distinct predictors. Repeated series retain the relevant premise identifiers. The model uses an aligned historical window, separate from the two dates used in an individual numerical check.

The v3 route takes priority over single-predictor on-demand v2. Frozen v1 reads the verified bundle for its narrower profile. A year-over-year inflation reading alone does not satisfy the original adjacent-month CPI and unemployment mapping. Missing history, an unsupported profile or a timeout leaves the factual results intact.

The browser presents in-sample fit, sample information, available direction and limitations separately. A model estimate does not change `assessment_status=not_assessed` into a causal conclusion. See the [service profiles](../../services/ere/README.md).

## UI and contracts

The [Claim](claim-preparation-flow.md) and [Discussion](discussion-preparation-flow.md) guides describe persistence and one recovery round. The web client renders the original text, source-level checks, calculation receipts and eligibility outcomes. The server supplies the baseline when a user resolves uncertainty.

## Implementation locations

- [Executor and dependency handling](../../services/api/src/antagonist_api/orchestration/argument_pipeline.py)
- [Factual gate](../../services/api/src/antagonist_api/orchestration/argument_gate.py)
- [Typed compiler](../../ml/src/antagonist_ml/inference/grounding_compiler.py)
- [Deterministic verifiers](../../services/api/src/antagonist_api/verification/)
- [Runtime contract](../../packages/contracts/src/antagonist_contracts/models.py)

## Operations and retirement

Use the [live startup guide](../../infra/runbooks/startup.md) for provider credentials. Missing Jev credentials cause an explicit dependency failure. The retired grammar and regex grounder remain in [test references](../../tests/reference/README.md). They cannot serve as a production fallback.

For historical measurements, see the [reliability validation](../milestones/ms4/documents/SURGICAL_RELIABILITY_RELEASE_2026-12-12.md) and [prior implementation record](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/docs/architecture/argument-verification-flow.md).
