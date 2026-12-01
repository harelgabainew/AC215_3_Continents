# Phase 6 baseline diagnosis

December 1, 2026. Baseline and subsequent corrections are separated below. Fresh
cloud inspection succeeded after sign-in; see the implementation report. This is
not a deployment record.

## Preserved baseline

Branch `feat/ms4-frontend-cleanup`, committed HEAD `afbe12b`, plus the uncommitted
Phase 3-5 candidate. A separate detached integration worktree contains a snapshot
of 159 candidate files. Original file hashes and copies remain under
`artifacts/phase6/baseline*`; local experiments were not copied or modified.
Main application source has not yet been replaced by this candidate.

## Confirmed execution boundaries

| Boundary | Observed baseline | Candidate response |
| --- | --- | --- |
| API, Discussion worker, Claim preparation worker | `ERE_ON_DEMAND=false` in all three; ERE URL configured | Separate `ERE_MODEL_CONTEXT` flag for v3, included in execution configuration fingerprints |
| PCE -> INDPRO | Frozen profile refuses a non-CPI/UNRATE pair | Additive v3 maps independently supported, source-owned checks to actual on-demand histories |
| Inference status | `not_assessed` is independent of optional ERE | Preserve this status; show model result separately |
| Reranker | mode `active`, available false, ValueError; 81 unavailable calls at snapshot | Reconstruct genuine v2 scoring documents for the pinned v2 checkpoint |
| Retrieval vs checkpoint | Runtime v3, checkpoint v2; weights `16cd8f0835fdc919...` | Keep v3 retrieval/grounding documents; version the scoring adapter separately |
| Logging | Gate/mapping exits and early reranker exits lack full per-call outcome logs | Add hashed-query or analysis/link outcome events, including skips/refusals |
| Cloud | Credential refresh rejected | Await Harel's sign-in; do not infer deployed flags from source |

## Numerical findings

Martin's long-run formula is sum(predictor lag coefficients) / (1 - sum(target lag
coefficients)). A positive denominator alone does not establish stable dynamics.
The candidate additionally checks the AR companion-matrix spectral radius and
withholds the quantity for unstable dynamics or denominator <= 1e-6. This is a
numerical guard, not a confidence or significance threshold.

The existing aggregation sums all flow-labelled series. Indexes and annualized
amounts should retain their scale across periods. The new path uses explicit mean
aggregation for indexes, percentages/ratios and annualized rates; other stocks use
last and other flows sum. Native monthly/quarterly/annual observations remain
unchanged at matching frequency. Incomplete periods/interior gaps are not filled.
Legacy v1/v2 outputs and methods are preserved.

Sources for the unit distinction: [FRED PCE metadata](https://fred.stlouisfed.org/series/PCE)
identifies annual-rate dollar units; [Federal Reserve IP methodology](https://www.federalreserve.gov/releases/g17/IpNotes.htm)
describes the production index. The specific aggregation implementation is our
explicit policy, not a claim that the agencies prescribe this model.

## Real FRED observations from the candidate service

- PCE -> INDPRO completed: 315 monthly fitted observations, August 2000–October
  2026, PCE retained, long-run model estimate -0.1034149496755491; about 2.5 seconds
  including acquisition. This concerns transformed series and the full fitted
  history, not causality or agreement with the March–April 2020 argument.
- CPIAUCSL -> UNRATE and jointly PCE + UNRATE -> INDPRO returned `missing_data`;
  no fitted result was attached. Exact missing-period inspection is pending.
- These direct numerical service calls are real FRED checks. They do not prove
  Jev extraction, factual verification or the complete Discussion workflow.

## Validation interruption

Docker's WSL VM reached approximately 214 MB available memory with its 4 GB swap
exhausted; a Python process was using approximately 12 GB. Docker requests returned
500 and the local API timed out. A full API suite was interrupted near 97%, with
one failure observed but no completed report. It must not be called passing.
Harel authorized restarting Docker Desktop. Recovery and lower-concurrency
validation are in progress. No volume deletion or repository reset was performed.

## Completed follow-up

Fresh authentication verified older deployed revisions and existing v1 Cloud
Logging traces; RAG remains off. October 2025 values are actually missing in
CPIAUCSL/UNRATE histories. The corrected PCE case and equivalent Discussion sources
reach the new model; the real joint-premise case reaches the missing-data refusal.
The original Docker test failure was traced to FastAPI callable caches retaining
test apps, and test-only cache teardown fixed the memory growth. A separate
frozen-fixture mismatch was CRLF conversion, corrected to exact original bytes.
See [the final report](PHASE6_IMPLEMENTATION_REPORT.md) for completed checks and
remaining hosted acceptance. Earlier observations remain the baseline record.
