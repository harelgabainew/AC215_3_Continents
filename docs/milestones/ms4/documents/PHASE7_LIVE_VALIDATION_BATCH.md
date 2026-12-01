# Phase 7 timing batch — December 1, 2026

Harel requested moving on to Phase 7 after branch publication. Run the following
small diagnostic batch within the existing cumulative $5 Vertex allowance; no
increase, account switch, cloud deployment or change to user submission limits.

- Two variants: the polling policy at `06bcd20` and the Phase 7 policy. Each runs
  the same PCE/INDPRO Claim and the five-source Phase 6 Discussion through real
  API routes, isolated SQLite state, durable workers and configured providers.
- Four analysis sessions total, at most 176 Jev calls and eight Vertex report
  calls. No automatic session retries or new batch directory to evade the cap.
  Existing local Jev credentials remain separate from Vertex ADC/report billing.
- The existing populated `vertex-validation-budget.sqlite3` remains authoritative;
  preserve prior usage and conservative uncertain reservations. Before this batch
  its accounting is $1.766716 of $5. This is not final billing or Jev pricing.
- Preserve every result, including unresolved/false/unsupported sources and failed
  calls. A scripted explicit continue action has zero user think time; no automatic
  clarification or recovery is attempted. Claim assessment is requested explicitly.
- Record first evidence available through the API, per-stage time, provider time,
  synthetic polling delay, usage, factual coverage and report outcomes. Imports,
  model service cold starts, browser rendering/polling and hosted queue latency
  are separate or unmeasured. Never call this a cloud or browser benchmark.
- Compare the identical recorded-outcome runs as the causal control: live outputs
  and provider latency can vary, so any live elapsed difference is descriptive.

The driver `scripts/benchmark_phase7_workers.py` refuses overwriting an existing
variant, counts calls across both variants and retains the original dollar ledger.
It is an operator script, never imported by application runtime code.
