# Phase 3 milestone A: bounded live comparison

**Historical status: Harel approved this bounded batch on November 30, 2026. It ran partially and its window expired; do not resume or reset it.** See the [current report](PHASE3_IMPLEMENTATION_REPORT.md) for the separately approved integrated batch.
The implementation can proceed offline. This batch is the remaining live check
before the milestone-A review; it is not a production rollout or acceptance of
the full Phase 3 interaction.

Use the five frozen, context-free inputs below, once through each path (ten
analyses total). Do not use annotations as prompts. Do not evaluate the reserved
partition while tuning. Freeze code/config hashes before the batch.

| Frozen input ID | Purpose |
|---|---|
| official-002-raw | Real BLS unemployment change and level, with its missing year preserved |
| control-compound-level | Same ordinary compound calculation with an explicit year |
| control-table-number | PCE price index versus spending, with a table-number distractor |
| control-false-level | Clearly false 95% unemployment; preserve the amount and let FRED refute it |
| control-headline | Ambiguous inflation headline; retain annual-rate and unsupported range predicates |

Comparison: retain the running pre-change image identity for the old extraction,
retrieval and grounding path. Use the new code and rebuilt RAG image for preparation.
Both receive the exact frozen text, reference date and time zone. Use one current
FRED vintage fixed for the batch; it is distinct from the claim's reference date
and the official release's original estimate. Do not label differences caused by
historical data revisions as grounding failures. Keep the legacy path's lack of a
preparation contract visible rather than inventing one for the baseline.

Limits across the batch: at most 330 Jev requests, 10 generation requests,
32 FRED reads, 500,000 input tokens and 80,000 output tokens. These are stopping
ceilings, not targets or measured estimates. The new path gets at most one initial
proposal and one repair per case. Preserve uncertain reservations, including the
existing 8,192-output-token Jev reservation. Do not lower that reservation just to
fit the remaining allowance. Stop on cancellation, an exhausted limit or an
unavailable provider; no automatic rerun of a failed case.

Keep the existing populated Vertex validation ledger and its $5 total cap.
The budget adapter must debit the same local admission accounting used by the
running stack and preserve its prior usage. An approved additional allowance must
be recorded with the exact prior counters and finite ceilings; no fresh user,
empty ledger, counter reset or changed calendar date may provide capacity. The
evaluation runner must pass controlled budget/timeout checks before provider use.
Any larger monetary allowance requires a separate concrete proposal.

The last read-only admission check showed 191,882 of 200,000 daily output tokens
accounted: only 8,118 remained, less than one normal Jev reservation. Re-read the
ledger immediately before execution. This is an operational block, not a failed
grounding case. A natural daily reset may remove the need for extra allowance;
it does not permit erasing accumulated validation spending.

Capture each raw provider request/response, actual candidates and reranking
status, field reviews (selected probability separately from provider confidence),
prepared predicates, exact observation requirements, completed factual receipts,
questions/issues, elapsed time and cumulative usage. Save secrets nowhere.
Report missing/changed meanings and unnecessary questions, not only readiness.
At least one supported ordinary operation must reach real FRED observations.
Do not mark milestone A complete while this comparison is blocked.
