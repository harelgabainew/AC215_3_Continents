# Jev grounding fixes — November 4, 2026

The tested fixes substantially improve Jev, but do not establish it as a replacement
for the current grounder. The selected two-call version scores 140/174 on the
golden set, 978/1,000 on explicit-ID catalog queries, and 23/24 on new stress cases.
Production code and earlier experiment evidence remain unchanged. Nothing here is
integrated into the application.

## Results

Scores are exact matches to the frozen **grounding interpretation**, including
dates, transformations, numerical predicates and alternative readings. They do
not measure whether the economic claim is factually true. Correct abstentions on
unsupported assertions count; API errors do not.

| Cohort | Current grounder | Previous Jev v2 | Selected Jev v3 | Grounder-first v3 replay |
| --- | ---: | ---: | ---: | ---: |
| Golden regression, 174 | 173 | 90 | 140 | 173 |
| Development paraphrases, 40 | 22 | 33 | 34 | 37 |
| Previously reserved paraphrases, 40 | 20 | 33 | 34 | 36 |
| Explicit-ID catalog templates, 1,000 | 995 | 736 | 978 | 995 |
| New stress cases, 24 | 10 | 19 | 23 | 22 |

Old v2 figures are preserved in the [previous report](../jev-grounding-v2-2026-11-04/README.md).
Both v2 and v3 were called on the same new 24 cases and candidate contexts in this
experiment. Other v2 figures are historical frozen runs, not fresh reruns.

The final Jev version accepted none of the 39 designated unsupported assertions
across golden, development, regression40 and fresh24. This is limited evidence,
not proof of safety: it still emitted four incorrect interpretations of supported
claims (two golden, one development, one regression40). The catalog run emitted
978 correct interpretations and abstained on 22. The new run emitted 15 correct
interpretations and abstained on nine, eight of which were expected abstentions.

The hybrid is an **offline replay** of the unchanged baseline-first policy, not a
deployed router. It introduces zero regressions relative to baseline on these
cohorts, but is not always best: on `fresh-12` it preserves a baseline error that
treats a CPI percent increase as an absolute index-point difference. Jev alone
gets that case right. The new hybrid also scores 36/40 on regression40 versus the
previous hybrid's 37/40. Do not promote either approach from these results alone.

## What changed and what was tested

1. **Complete date candidates.** Python identifies source spans such as ISO dates,
   month/year and quarter/year. Jev selects a complete candidate and its role,
   instead of independently selecting year, month and day. The model still makes
   the selection; this is a model-assisted parser, not unconstrained extraction.
2. **Signed currency and missing amounts.** Normalize `-$37`, `$-37` and Unicode
   minus without losing the sign or precision. If an explicit marked amount is
   present but unselected, abstain instead of substituting an implicit zero.
3. **One calculation choice.** Derive compatible form, transformation and
   aggregation fields from one typed choice, removing contradictory independent
   choices. Existing representation and calendar checks still apply.
4. **Wording versus precision.** Ask whether the source states a measured,
   approximate, exact, greater-than or less-than amount; apply the numerical
   precision policy in code. This improves rounded values but still disagrees
   with two legacy exact-change references. Labels were not changed.
5. **Reviewed series alternatives.** Only allow alternative-series pairs found in
   `configs/metric_phrases.json`, instead of arbitrary same-unit/frequency pairs.
6. **Actual sequential calls.** The first call selects scope, metrics, periods,
   amount and unit evidence. The second sees those selected options and their
   probabilities, chooses the calculation/comparison, and checks whether the
   selected metric definitions fit the source's population and geography.

The sequential `result.stages` array stores each actual request and provider
response. `result.response` is explicitly tagged as a local merge of their
disjoint answers; it is not a raw single-call provider response.

### Development sequence

These are cumulative changes and single model runs, not repeated randomized
experiments that isolate each change's causal effect. All failed variants remain
in the evidence archive.

| Golden run | Exact / 174 | Unsupported assertions accepted |
| --- | ---: | ---: |
| Complete dates and signed amounts | 98 | 0 |
| Add unified calculation | 116 | 1 |
| Add precision policy | 129 | 1 |
| Add reviewed series alternatives | 135 | 1 |
| Initial two-call definition check | 50 | 0 |
| Refined two-call definition check, selected | 140 | 0 |

The single-call variants accepted a teen-unemployment claim using a broader
16–24 population. The selected definition check rejects that mismatch. Its first
version was too broad and rejected many valid claims; the final instruction
checks the entity definition independently of truth, calculation and dates.
It still over-rejects some valid inflation claims, so it needs further work.

An offline threshold sensitivity check on the same saved golden responses found
that changing complete-date selection thresholds from 0.65 to 0.50 or 0.80 did not
change the selected score. Lowering the definition threshold to 0.50 reduced it
to 139/174 and reintroduced an unsupported acceptance. The final threshold stays
at 0.65. These model probabilities are not demonstrated calibrated probabilities
of correctness.

### Concrete fixes and remaining failures

- The original `about -$37 a barrel` golden claim now preserves the negative
  amount and its rounding interval, and scores correctly.
- Both complete source dates were selected correctly in all 1,000 catalog cases.
  Previously, the first month was selected correctly in 891/1,000. Correct source
  extraction still does not guarantee the date is valid for a series' calendar.
- On fresh cases, v3 fixes v2's ISO-date failure, negative-currency failure,
  measured `4.20%` versus exact-value confusion, and a cross-series comparison
  failure. It retains v2's correct answers on the other cases.
- The fresh failure is `By December 2021, GFDEBTN was approximately $29.50
  trillion.` Its frozen reference uses Q4 2021. The date-to-quarter representation
  is rejected; no silent month-to-quarter conversion was added after seeing it.
- Golden accepted mismatches are the homeownership seasonal variant and the
  CPI alternative-series set. The latter also differs from the baseline's frozen
  reference; neither method gets credit for it.
- Two accepted change assertions use rounding intervals where legacy references
  require equality: `150000 jobs` and `0.25 index points`. A consistent reviewed
  precision contract is still needed across legacy and compositional paths.
- Of the 22 catalog abstentions, five are future-dated relative to the fixed
  reference date, eight fail representation/calendar checks, and nine fail
  semantic/definition confidence or scope checks. The five future labels remain
  unchanged even though abstention is sensible. Calendar failures include fiscal
  year endpoints and special observation schedules.

## Evaluation boundaries

The candidate was selected on golden174 and development40. Its source hashes,
thresholds and the fresh24 hash were frozen in [final-freeze.json](final-freeze.json)
before fresh and catalog outcomes. No policy changes followed those outcomes.
The old reserved40 is now a regression set, not an unseen benchmark.

The 24 new cases were authored by the coding agent and contain literal series IDs;
they are not independently human-reviewed natural claims. Their candidates reuse
actual indexed metadata from the earlier exact-ID lookup exports. No new live
retrieval or reranker quality claim is made here. The older cohorts reuse the
same frozen actual retrieval exports for parity with the previous experiment.

The 1,000-series evaluation uses one explicit-ID comparison template per series.
It demonstrates broad metadata/calendar handling, not arbitrary phrasing across
the entire catalog. Relative dates not covered by the source-candidate grammar
remain a limitation. Causal reasoning and multi-claim argument decomposition are
still outside this single-claim experiment.

All historical checks use the original reference date **2026-10-18**, not today's
date. Reference labels and the exact scorer were preserved. Source-date selection
counts and every score are in [results/summary.json](results/summary.json).

## Evidence, validation and cost

- [Evidence archive](results/evidence.zip): full inputs, prompts, raw responses,
  merged interpretations, all scored runs, threshold sensitivity and source.
- [Archive manifest](results/evidence-manifest.json): archive/member SHA-256 hashes.
- [Summary](results/summary.json): scores, errors, API usage and latency per run.
- [Tests](test_fixes.py): 10 offline tests passed, covering source dates, signed
  currency, missing amounts, reviewed alternatives, uncertainty and guards.
- [Evidence packager](package_evidence.py): validates both experiments' frozen
  source hashes, the old archive hash, fresh labels, sequential handoffs and
  disjoint response merges; scans archived contents for the actual local key.

This experiment made **3,744 provider calls** across development and final runs,
including the new v2 comparison. They consumed **19,362,911 input tokens**:
approximately **$0.813** using the previously recorded $0.042/million-input price
and free-output assumption, not an invoice. Sequential cases count as two calls;
merged responses are not counted again. Hybrid replay makes zero provider calls.

The final golden two-call path had roughly **440 ms median / 524 ms p95**
case latency, versus **231 / 271 ms** for the single-call series variant. These
measure the experiment's provider/adapter work, excluding retrieval and downstream
verification, with two concurrent workers. Catalog used four workers. This is
not an end-to-end production latency benchmark.

## Reproduce

Use the repository checkout at `fceab5bce295de04a3efca221a276cfe4fdb3c6c` plus
these experiment files. The recorded calls used the v2 locked SDK environment
(`typesafe-sdk==0.7.5`), shared by these scripts. The copied v3 lockfile records the
same dependencies. No production dependency upgrade is required.

For offline scoring after extracting `results/evidence.zip` into this folder:

```bash
uv run --project ml --locked python experiments/harel/jev-grounding-v3-2026-11-04/score_results.py \
  --results experiments/harel/jev-grounding-v3-2026-11-04/runs/final-fresh/results.json \
  --cases experiments/harel/jev-grounding-v3-2026-11-04/fresh-cases.json \
  --baseline experiments/harel/jev-grounding-v3-2026-11-04/runs/baseline-fresh.json \
  --output experiments/harel/jev-grounding-v3-2026-11-04/runs/recheck-fresh.json
```

For a new paid API run, with `JEV_API_KEY` already in the local root `.env`:

```bash
uv run --project experiments/harel/jev-grounding-v2-2026-11-04 --locked python \
  experiments/harel/jev-grounding-v3-2026-11-04/runner.py \
  --adapter semantic --arm series --sequential \
  --cases experiments/harel/jev-grounding-v3-2026-11-04/fresh-cases.json \
  --retrieval experiments/harel/jev-grounding-v3-2026-11-04/runs/fresh-contexts.json \
  --directory experiments/harel/jev-grounding-v3-2026-11-04/runs/new-fresh --workers 2
```

On this Windows/WSL machine use `uv.exe` and `--link-mode copy`. Run directories
are immutable: choose a new destination. Do not rerun `prepare_fresh.py` to change
labels. The copied `dataset.py` supplies canonicalization; its legacy dataset
generation CLI is not configured as a standalone v3 benchmark builder.

## Next decision

Keep this experimental. The next useful work is to establish one precision and
calendar policy, improve semantic selection without weakening definition checks,
and evaluate independently reviewed natural claims without explicit IDs. Any
hybrid promotion also needs a deliberate way to resolve baseline/model conflicts;
blindly preserving every baseline acceptance can preserve a wrong interpretation.
