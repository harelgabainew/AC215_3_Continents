# Jev schemas → live FRED → existing calculations

**Executed November 4, 2026.** The downstream handoff works for every eligible
schema in the saved best-candidate experiment: **144/144 reached the existing
verifier**, with **144/144 independent numerical checks agreeing**. There were
no provider or runtime failures. The numerical outcomes were **84 supported,
58 refuted, and 2 insufficient-evidence results** because reviewed alternatives
disagreed. Refutation and correctly withheld verdicts are successful execution
outcomes, not failed tests.

The [integration plan](../../../docs/milestones/ms3/JEV_INTEGRATION_PLAN.md) describes
the actual production files and interfaces that would change. No production
implementation, model, catalog, original golden label, or previous experiment
output was modified. No commit or push was performed.

## What was tested

Inputs are actual saved outputs from the final `ground_natural.py`, `targeted`
candidate in the [previous experiment](../argument-decomposition-v2-2026-11-04/README.md).
This is a continuation from its emitted native schemas, not a new Jev run or a
live multi-claim API endpoint. There were zero new model calls.

Across 112 argument inputs, the extracted statements include:

| Statement outcome before fetching | Count | This test's behavior |
| --- | ---: | --- |
| Eligible native schemas | 144 | Fetch required real FRED observations and verify |
| Grounding abstentions | 29 | Preserve abstention; no HTTP requests |
| Hypothetical, alternative or future scope/type | 37 | Preserve skipped status; no HTTP requests |
| Total extracted statements within bounds | 210 | All accounted for |

Ten no-claim inputs have no statements; two seven-statement inputs are overflow
and do not emit executable statements. The [argument records](results/arguments.json)
retain them, along with original reasoning links. Links stay `not_assessed` and
are never upgraded based on the numerical results.

The eligible operations were 137 temporal comparisons, six level/threshold checks,
and one cross-series comparison. Twenty-six use a year-over-year transformation;
118 use levels. This run does not establish coverage of amount-of-change or
annual-mean operations, arbitrary full-history analysis, forecasting or ERE.

## Exact execution boundary

[run.py](run.py) imports the production `ClaimSpec`, `claim_problem`,
`ObservationClient` and `QuantitativeVerifier`. It uses the saved schema unchanged,
with an additional scope check before any fetch. The shared date-expansion helper
determines required dates, including year-earlier CPI points for inflation rates.

The full run requested **259 distinct series/date points across 21 series**. It
made **259 real FRED HTTP requests**; a same-run exact-response cache served another
163 repeated reads. An earlier two-claim smoke made eight additional real requests.
All provider responses in the full run used the realtime interval
`2026-11-04`–`2026-11-04`; these are then-current observations and may incorporate
revisions. They do not reconstruct what was known at an older historical release.

The cache is experiment instrumentation around the existing HTTP call. It only
reuses identical series/date requests when the provider realtime interval matches
any requested pin. Raw responses retain their original wire timestamp. The
unchanged observation client assigns `acquired_at` when constructing each claim's
evidence batch; that is not a new network-acquisition timestamp for cached reads.
Production caching and cross-claim vintage coordination require an explicit design
in the integration plan.

The test fetches the observations required by each calculation, rather than a bulk
training history. No nearby-date substitution, guessed values or fixture fallback
is allowed. Missing/provider failures have different outcomes from factual refutation.
The saved native schema is not repaired by expected labels or the regex grounder.

## Worked example

User input:

> Inflation rose from January 2020 to January 2021; therefore, unemployment rose from March 2020 to March 2021.

The two statements are checked independently using their own periods:

| Claim | Actual fetched calculation | Result |
| --- | --- | --- |
| Inflation rose | Seasonally adjusted CPI year-over-year inflation: 2.599768% → 1.373844%, a decrease of 1.225924 percentage points. The unadjusted CPI reading also decreases: 2.486572% → 1.399770%. | **REFUTED**; both reviewed readings agree |
| Unemployment rose | UNRATE: March 2020 4.4% → March 2021 6.1%, an increase of 1.7 percentage points. | **SUPPORTED** |

The CPI calculation needs January 2019, 2020 and 2021 for each of the two CPI
series; January 2020 is shared between the two year-over-year rates. Together
with two UNRATE points, the example requires eight distinct observations.
The “therefore” link remains an asserted, unassessed inference. No whole-argument
truth or causal conclusion is computed.

See [the full example](results/example-ARG-006.json) for schema fields, exact
provider values, dates, source URLs, calculation text and independent fractions.
The [three-claim example](results/example-EDGE-036.json) returns supported,
refuted and supported results separately.

## Two appropriate insufficient-evidence outcomes

- `NAT-002:C1`, inflation fell from August to September 2023: the seasonally
  adjusted CPI reading decreases, while the unadjusted reading increases.
- `NAT-008:C1`, consumer prices rose from November to December 2019: seasonally
  adjusted CPI increases, while the unadjusted CPI level decreases.

Both yield `INSUFFICIENT_EVIDENCE` with `AMBIGUOUS_READING`. The system does not pick
the favorable series to force a verdict. These are interpretation ambiguities,
not missing-provider or HTTP errors.

## Independent verification and replay

[arithmetic.py](arithmetic.py) independently expands the tested period forms and
recalculates rates, differences, cross-series comparisons and threshold predicates
using exact fractions over the actual observations. It does not call the
production verifier's arithmetic helpers. All 144 verdicts and applicable rounded
calculation values agree. This verifies arithmetic **conditional on the emitted
interpretation**, not whether Jev understood every original argument correctly.
The preceding extraction/schema accuracy limitations remain in force.

A second complete run used recorded HTTP responses with network access disabled
by the harness's replay path: all 210 statuses, 144 verdicts and calculation fields
matched, with zero real HTTP calls. Thirteen offline checks cover safe scope skips,
the recorded smoke, missing evidence, metadata corruption, disagreement among
alternatives, and provider-error isolation. Synthetic corruptions in those tests
are explicitly offline controls, not live FRED findings.

## Reproduce or inspect

From repo root, use the API's existing locked environment. On this WSL machine,
the executable is `uv.exe`; elsewhere use `uv`:

```bash
uv run --project services/api --locked python -m pytest experiments/harel/argument-fred-handoff-2026-11-04/test_handoff.py -q
```

For a new live run, supply the local root `.env` and a new output tag:

```bash
uv run --project services/api --locked --env-file .env python experiments/harel/argument-fred-handoff-2026-11-04/run.py --tag NEW-LIVE-RUN
```

`--argument ARG-006` limits it to the worked example. The default consumes all
saved best-candidate statements. Existing run directories cannot be overwritten.
The input files are hashed and included in [evidence.zip](results/evidence.zip),
so a checkout without ignored previous `runs/` needs the archive extracted first.

To replay captured data without credentials or network requests:

```bash
uv run --project services/api --locked python experiments/harel/argument-fred-handoff-2026-11-04/run.py --tag NEW-REPLAY --replay experiments/harel/argument-fred-handoff-2026-11-04/runs/full/http.json
```

[summary.json](results/summary.json) records counts and timing.
[evidence-manifest.json](results/evidence-manifest.json) hashes every archived
member. The archive includes schemas, graph inputs, redacted HTTP parameters/raw
provider responses, verifier outputs, independent calculations and source identities.
Packaging checks actual local key strings, excludes `.env`, and never persists
credential-bearing URLs. The small [smoke fixture](smoke-fixture.json) is for
offline tests only, never a runtime fallback.
