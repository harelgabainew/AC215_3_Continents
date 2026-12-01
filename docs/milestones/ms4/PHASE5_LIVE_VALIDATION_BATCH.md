# Phase 5 local validation batch

December 1, 2026. Harel authorized Phase 5 end to end and testing everything in
this turn. This batch applies that authorization while retaining the previous
$5 cumulative Vertex accounting cap. It is development validation, not an
independent accuracy benchmark or a cloud deployment.

- One new Claim: PCE/industrial production, followed by its explicit assessment.
- Two new Discussions: mixed factual evidence/tone with a main post; conflicting
  normative comments with an inferred topic and inflammatory language.
- At most nine generation attempts across the batch, with the existing per-call
  token/context bounds and original populated USD ledger. Keep all previous usage
  and uncertain reservations. No budget reset or ledger replacement.
- Use real Jev, retrieval/FRED and the configured Vertex report/topic provider.
  Jev remains its separately configured service; the Vertex ledger does not meter
  Jev charges. Existing per-session Jev/FRED limits remain in force.
- Stop ordinary workers during the operator batch; run the same durable workers
  with a recording, budget-enforcing generator wrapper. Submit through the actual
  local API. Continue from partial evidence without optional recovery, so the new
  reports must explain the evidence actually available.
- Record requests, evidence, roles, usage, failures and original ledger balance.
  Then inspect those saved results in the browser and restore ordinary local
  workers. Keep production imports independent of validation scripts.

Runner: `scripts/evaluate_phase5_live.py`. The original ledger is
`docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/vertex-validation-budget.sqlite3`.
It uses the ledger's already recorded conservative rates/model restrictions;
accounting is not a fresh cloud invoice. No paid run is claimed merely by creating
this document; observed outcomes belong in the implementation report.

## Corrective rerun under the end-to-end testing authorization

The first pass used five generation calls: Claim assessment completed, but each
Discussion had a rejected case and therefore no arbiter. Recorded outputs exposed
array cardinality failures and causal wording added to an unspecified inference.
Preserve those attempts under `artifacts/phase5-live/`. The correction uses scalar
summary/conclusion objects and a narrow inference-kind guard; no runtime retry is added.

Rerun the two Discussions as new sessions with `--discussions-only`, at most nine
additional generation attempts (fourteen across both passes), still using the
original cumulative $5 ledger. This is a bounded corrective test under Harel's
explicit instruction to implement/test end to end and fix regressions, not a reset
of any prior allowance. No extra Claim call is needed; its completed evidence and
assessment are retained. Record corrected results separately.
