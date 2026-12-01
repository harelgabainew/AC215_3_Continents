# Phase 3 current status - November 30, 2026

**The implementation below has been superseded by the [implementation and validation report](PHASE3_IMPLEMENTATION_REPORT.md).** The durable API, worker, clarification UI and range executor are now connected locally. Live acceptance remains open because the clarified headline still fails the review policy and meaningful live receipt reuse has not been demonstrated. No publication or deployment is recorded.

The earlier checkpoint is preserved below as historical evidence; its statements about missing routes/UI/accounting are no longer current.

---

# Historical Phase 3 implementation checkpoint — November 30, 2026

**Local, unpublished work. Phase 3 is in progress.** Harel authorized starting
Phase 3 and subsequently directed continuing the plan without spending more time
expanding recovery. The existing Gemini-proposal/Jev-review path remains provisional;
this direction does not establish model quality or remove the final live checks.

## Implemented foundations

- Frozen development inputs: 24 official excerpts, raw/context variants, ten
  authored controls and six reserved inputs. Annotations are separate from inputs.
- Versioned preparation models, schema exports, generated browser types and guards.
  Shared-word predicates are allowed by the new argument version; legacy responses
  retain their validation. Seven controlled states have rendering checks.
- Shared acronym/explicit-ID handling; equivalent date candidates retain all source
  occurrences; unsupported calculations preserve their cause.
- Opt-in preparation with actual retrieval, a proposal, Jev field/coverage review
  and at most one repair. Existing deterministic verification handles ready checks.
  No new public preparation route or homepage flow has been enabled.

## Real evidence so far

The [partial live batch](../evidence/phase3-implementation-2026-11-30/live) contains
two old-path extraction failures, a recorded new-path credentials preflight failure,
a Vertex numeric-enum rejection, and one completed new-path compound analysis.
The enum transport was corrected without weakening server literal validation.

For the explicit February 2024 unemployment example, the new path retained two
predicates and verified the 3.9% level using real FRED observations. The 0.2-point
change remained blocked by context review. This is partial recovery. The other
three declared pairs have not run. The 24 examples have not all been evaluated
fresh through this path. The batch's raw reservations and failures remain recorded.

## Step 3.5: durable repository foundation

`services/api/src/antagonist_api/preparation/repository.py` uses the existing
transactional document adapters with a separate `claim_preparation_v1_` namespace.
It supports owner checks, idempotent creation/answers, revisions, expiring worker
leases, cancellation, separate answer context, a durable pending-work marker and
per-check receipt persistence. Provider work is outside transactions.

Reuse keys include the original source, predicate evidence, semantic interpretation,
numerical check, catalog/compiler/verifier identities and acquisition/vintage policy.
They deliberately exclude the preparation revision. After an answer, no receipt is
declared usable until a fresh reviewed plan matches its key. Changed checks and all
derived assessments lose their current association; historical receipts remain.
Completed receipts survive a later execution failure.

Six controlled SQLite tests pass: unchanged/changed-check reuse, duplicate answer
and creation, owner/revision/expiry/cancellation guards, competing worker claims,
late publication and evidence-policy changes. These tests use controlled model
interpretations and the real verifier on missing test observations. They establish
repository behavior, not meaningful live clarification or successful factual checks.

**3.5 remains incomplete.** The repository currently has usage/call storage fields
but no production accounting adapter. Public contracts/routes, admission/cumulative
provider budgets, worker dispatch/recovery, capabilities and full session lifecycle
checks must be connected before exposing this flow. Expired running work currently
rejects publication; recovery/terminalization still needs the worker layer. The
existing Discussion worker must never consume these documents.

## Continue in this order

1. Finish 3.5: production budget/admission control, distinct worker, authenticated
   create/read/answer/execute routes and an integrated durable fixture cycle.
2. Build 3.6: homepage questions connected to that backend, including unknown and
   irrelevant answers. Present the partial-evidence choice at this step.
3. Implement 3.7: full interval highest/lowest calculation, coverage and ties.
4. Complete 3.8: fresh integrated provider checks within authorized remaining
   allowances, reserved examples, browser flows, evidence reuse and release checks.

The broader recovery research, Discussion reuse, ERE expansion and agent redesign
remain outside this increment. No commit, push or deployment has been performed.
