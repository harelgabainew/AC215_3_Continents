# Phase 3 integrated validation batch

Status: explicitly approved by Harel and executed November 30, 2026. See the [results and remaining acceptance gates](PHASE3_IMPLEMENTATION_REPORT.md). This is a finite local validation allowance,
not a production budget increase or a cloud deployment.

Run the real preparation HTTP routes, durable repository, worker, configured
RAG/Jev and Gemini proposer, and FRED. Preserve the populated shared admission
database and original Vertex cost ledger. Keep its **$5 cumulative total cap**,
including all prior calls and uncertain reservations. Never reset counters.

Eleven sessions, at most six simulated clarification answers in total:

1. Original inflation headline, followed by explicitly supplied US CPI-U,
   not-seasonally-adjusted annual inflation, September 2024, inclusive May to
   September 2024 comparison. Preserve the original 3.8% assertion even if false.
2. Frozen `official-002-raw`, followed by its source's explicit February 2024 date.
3. Frozen `control-compound-level` (change and resulting level).
4. Frozen `control-false-level` (95% unemployment).
5. A revision-only assertion: "The January 2024 unemployment rate was revised
   down by 0.1 percentage point in the February release." Unsupported operation
   must remain visible; use "I don't know" if clarification is offered.
6–11. Frozen `reserved-01` through `reserved-06`, once each without added context.

If the headline offers partial evidence, execute it first, then supply context
and compare retained receipt IDs. Do not invent missing data or suppress failures.
Capture raw prompts/replies, candidates, review decisions, questions and simulated
answers, exact FRED observations, receipts, timings, usage and screenshots.
Use existing old-route compound/false receipts where available; if absent, at most
one old-route baseline for each of those two controls is included below.

Ceilings across this batch: **200 Jev calls, 34 generation calls, 80 FRED reads,
1,000,000 input tokens, 170,000 output tokens, 11 preparation sessions and two
legacy baseline runs**, with a two-hour execution window. These are ceilings,
not predicted consumption. Stop at the first exhausted cap or provider outage;
no automatic retry of a failed model run. Existing sessions, usage and cost
reservations remain counted. Record additional admission allowance separately
without increasing the ordinary application defaults.

Freeze code/config hashes immediately before execution. Reserved inputs are
evaluation inputs only; no labels enter prompts and no tuning on their results.
Controlled HTTP/browser tests and synthetic numerical tests remain separately
labelled. Report exact denominators and remaining failures; completion counts
alone cannot establish correctness or Phase 3 acceptance.
