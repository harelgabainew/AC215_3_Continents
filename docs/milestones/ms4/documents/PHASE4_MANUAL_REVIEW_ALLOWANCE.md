# Phase 4 manual-review allowance

**Status: superseded for local manual use.** Harel subsequently explicitly requested removing submission limits for himself. `LOCAL_UNLIMITED_DAILY_USAGE=true` now exempts the configured local SQLite development identity from ordinary daily submission/provider totals; it is rejected in hosted environments. The two-session proposal below was never activated and is preserved as history. Finite automated validation policies still retain their own limits. See [the diagnosis and correction](PHASE4_CAPACITY_DIAGNOSIS.md).

**Earlier proposal:** Harel requested a bounded
manual-review allowance after the local shared daily allowance was found exhausted.
This is separate from the six-session Phase 4 validation batch, which remains
deferred. No provider call, counter reset or allowance extension was made while
preparing this document.

## Proposed scope

| Limit | Maximum for this new review |
| --- | --- |
| New sessions | Two: one Claim and one Discussion |
| Discussion input | Up to three attributed sources, within existing text limits |
| Clarification submissions | Two in total; one additional topic confirmation |
| Generation calls | 19 total: at most 8 Claim, 8 Discussion preparation/topic, 3 case/arbiter |
| Jev calls | 100 additional calls |
| FRED reads | 80 additional reads |
| Input/output tokens | 400,000 input and 100,000 output, across accounted providers |
| Vertex spending reservation | At most $1 additional, also within the original $5 cumulative cap |
| Duration | 60 minutes from activation, ending earlier at UTC midnight |

These are ceilings, not promised capacity or expected consumption. Existing
per-session limits still apply; stop at whichever limit is reached first. No
automatic retry of a failed provider call, replacement session, legacy-route
baseline or background evaluation is included. Harel chooses the inputs and
provides any factual clarification; the operator must not invent missing context.

Suggested review: one dated compound Claim and a pasted Discussion with one
ambiguous comment and no supplied title. Review partial evidence, clarify only
the affected source, and inspect the proposed topic before confirming it.

## Accounting baseline, observed November 30

The original local Vertex ledger is
`docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/vertex-validation-budget.sqlite3`
(ignored local state, not a published artifact). A read-only query found 89 calls:
83 measured and six reserved/uncertain. Total accounted usage was **$1.407825**,
including **$0.155693** retained uncertain reservations; the recorded cumulative
cap was $5. This is local reservation accounting, not a verified cloud invoice or
a cap on Jev charges. Do not release uncertain reservations or start a new ledger.

The running application's November 30 admission snapshot contained 25 jobs,
384 Jev calls, 49 generation calls, 56 FRED reads, 1,317,235 input tokens and
336,505 output tokens. These counters cover a different scope from the Vertex
ledger; do not add or equate the two. Re-read both immediately before activation.

Jev uses its separately configured service/key; Vertex supplies the configured
Gemini preparation/report generation. This proposal does not move Jev to Vertex
or combine the accounts. Jev's own available credit is not established here.

## Activation procedure and required safeguards

The ordinary Compose application does **not** enforce this proposed batch merely
because this file exists. Do not raise global daily constants or directly edit
the admission counters. Activation must use a local-only operator wrapper, with
all of the following verified offline before any new paid call:

1. Preserve/back up the shared SQLite store and original populated USD ledger;
   record current usage and runtime fingerprints. Require no active work before
   replacing API/worker processes. Do not reuse earlier batch authorization keys.
2. Attach a new expiring policy to both Claim and Discussion repositories, covering
   admission, the specific session IDs, clarification/topic actions and all provider
   reservations. Limits are baseline plus the increments above; prior usage stays.
3. Wrap generation in both workers with the same cumulative USD ledger and a new
   batch reservation ceiling. Enforce both the $1 delta and $5 total transactionally,
   retaining unknown outcomes. Verify the configured model and recorded pricing;
   if its reservation rates cannot be justified, stop rather than guess.
4. Ensure ordinary workers cannot consume review work without those guards.
   Block extra sessions, excess sources/actions, old session retries, expiry/day
   rollover and calls without a reservation. Test concurrent reservations and
   restart behavior offline. A terminal/expired batch cannot renew itself.
5. Show the final limits and request activation approval for this specific batch.
   After approval, start the guarded local processes and confirm health without
   invoking provider readiness probes. Record each manual attempt, including
   failures, as review evidence, not a general quality benchmark.
6. On expiry/exhaustion, stop new calls, preserve results/counters/reservations,
   and restore the ordinary configuration. Never restore an older usage snapshot.

**Current practical limit:** the UI is available at http://127.0.0.1:5175, but the
exhausted normal allowance can block new analyses. Preparing this proposal has
not made new analyses available. No cloud configuration or deployment changed.
