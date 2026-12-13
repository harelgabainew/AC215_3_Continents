# Compatibility checks

Use this guide when replacing an index, model, service image or UI bundle. The [contract guide](../../packages/contracts/README.md) describes the coordinated update process.

## Retrieval and evidence

The [operations section](argument-verification-flow.md#operations-and-retirement)
explains what each probe establishes. The
[recorded integration evidence](../milestones/ms2/evidence/chunked-retrieval-live.json)
identifies the catalog fingerprint, document policy and collection used in the
October 16 run. A response alone is not a complete frozen replay bundle.

The browser additionally checks generated transport types against the exported
schemas, then validates network fields and evidence references at runtime.
See [contracts](../../packages/contracts/README.md) for the coordinated update commands.

The optional RAG reranker validates all checkpoint file hashes, catalog identity,
encoder revision, document policy and inference settings before loading locally.
A failed artifact reports `/ready.reranker.available: false` without invalidating
a complete index. Active responses disclose fallback status and preserve order;
the API adds a warning. The API no longer loads selector/verdict artifacts.
The immutable checkpoint's original policy and runtime ordering policy have
separate identifiers. See [active validation](../milestones/ms2/reranker-active.md).

## Contracts and verification

Contract 0.10.0 retains `verification_check` introduced in 0.8.0. The compositional verifier validates
its required observation set, units, dates, unique IDs and common acquisition/
realtime provenance; all alternative readings must agree. See the
[contract instructions](../../packages/contracts/README.md) and
[compositional verifier](../../services/api/src/antagonist_api/verification/compositional_verifier.py).

The [DVC index pointer](../../data/index-backup.dvc) identifies a restorable
metadata index, not a numerical-history snapshot for a live claim. Its
[restore evidence](../milestones/ms2/evidence/dvc-restore-2026-10-19.json) is dated.

The current argument contract checks source spans, statement/result ownership
and link/gate references. Jev model/prompt/compiler versions accompany the
per-claim grounding; analysis-time observations use a shared acquisition policy.

## Statistical context

The [ERE guide](../../services/ere/README.md) describes the configured multi-predictor path, on-demand requests and the original frozen profile. Validate the request and response versions together. An unavailable analysis must preserve completed facts.

### Frozen report checks

The optional ERE service validates the immutable profile/report/manifest bundle
before serving it. The application and browser bind attached results to analysis,
link, premise and conclusion IDs, exact target/predictor transformations and an
inclusive month-start window contained in the fitted sample. The pure mapping
requires explicit adjacent-month CPIAUCSL percentage change and UNRATE level
checks; it rejects alternate series and ordinary year-over-year inflation. A
different metric cannot reuse this report just because its series name is similar.

ERE provenance includes profile, method version, run ID, snapshot ID, report hash,
data vintage and fitted sample. The result retains `context_only: true`,
`evaluation_mode: in_sample`, `causal_status: not_established`,
`direction_status: not_assessed` and `uncertainty_status: not_evaluated`.
These checks establish a compatible frozen diagnostic, not held-out forecasting
quality, a causal relationship or a live reconstruction of the original data vintage.
Failures preserve factual results and become separate ERE states.

The [original integration record](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md) captures that specific profile. Validate browser and backend compatibility together. Reading an older fixture in Python alone does not establish browser compatibility.
