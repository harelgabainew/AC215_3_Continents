# Jev single-claim grounding experiment — November 4, 2026

Harel's isolated MS3 investigation. This compares the existing production grounder
with Jev on claim interpretation. It does not enable Jev in the application or
change the MS3 plan, contracts, retrieval, FRED verification, or production locks.

## Result

**Jev works through the API and improves coverage of these paraphrases, but this
first configuration is not a replacement for the existing grounder.** It declines
six original supported cases and seven supported paraphrases. Every accepted Jev
interpretation matches the reference in this small sample; that does not establish
general safety or calibration. No prompt, threshold or dataset was retuned after
the run.

| Separate evaluation sets | Current grounder | Jev adapter |
|---|---:|---:|
| Original regression: exact result including abstentions | 30/30 (100%) | 24/30 (80%) |
| Original regression: supported claims grounded correctly | 20/20 | 14/20 |
| Original regression: correct abstentions | 10/10 | 10/10 |
| New paraphrases: exact result including abstentions | 12/30 (40%) | 23/30 (76.7%) |
| New paraphrases: supported claims grounded correctly | 3/20 | 13/20 |
| New paraphrases: correct abstentions | 9/10 | 10/10 |

Here, “supported” means the reference permits grounding; it does not mean that
the underlying economic assertion is factually supported.

There were **60 successful API responses**, all from `jev-1.14.0`, with no API
errors, malformed responses or Jev local validation rejections. Jev accepted 27
claims and abstained on 33. All 40 positive cases had the correct dates, amounts
and units available in the literal candidate pool, so these misses were model
routing decisions, not missing source candidates.

The baseline's paraphrase results include 24 abstentions and three outputs that
cannot faithfully become the six-slot target. These count as failures here rather
than being relabeled as abstentions or silently simplified. In particular, the
baseline parsed the `2 percent` payroll paraphrase as an absolute change, and an
unsupported CPI `percentage points` paraphrase produced a richer check. Its
`0.2 percentage points` unemployment paraphrase used approximate rather than exact
amount semantics. Those full checks are retained for follow-up; this experiment
does not test their downstream numerical verdicts or change their implementation.

Median Jev request time was **207 ms**, p95 **267 ms**; the first request took
320 ms and the remaining requests had a 207 ms median. This is one sequential
session, not a controlled cold-start benchmark. Baseline medians were 0.045 ms
on original cases and 1.322 ms on paraphrases, excluding Python import/startup.
The 60 calls reported 147,057 input and 18,397 output tokens. Using the documented
[$0.042 per million input tokens](https://docs.typesafe.ai/models), the estimated
inference cost is **$0.00618**, excluding the separate 370-input-token connectivity
probe. This is an estimate, not a billing statement. There was no fine-tuning.

Evidence: [full case-level results and raw model answers](results/first-comparison.json),
[machine-readable summary](results/summary.json), and
[connectivity probe](results/connectivity-probe.json). The live pass ran on
November 4, 2026, 11:36:22–11:36:41 UTC. Results include exact predictions, full
baseline claims, model gate values, request hashes, source hashes and latencies.

## What worked and what failed

Jev correctly interpreted wording such as “From May 2024 to June 2024, the U.S.
unemployment rate went up,” where the current grounder abstained. It also handled
the reversed comparison “May 2024 had lower U.S. total nonfarm payroll employment
than June 2024” with the correct chronological `higher` operator. These
are observed wording improvements within the fixed three-series task.

| Observed weakness | Recorded evidence | Interpretation / follow-up |
|---|---|---|
| Equality triggers amount uncertainty | `UNRATE-3` amount-present probability 0.50; unchanged PAYEMS 0.77; CPI 0.70 | There is no literal amount in these claims. Refine and independently evaluate the magnitude question; do not infer a zero quantity from equality. |
| The broad unsupported-qualifier question blocks valid claims | PAYEMS decrease 0.21 and +200000 jobs 0.24 exceed the fixed 0.20 cutoff | Separate specific unsupported conditions into clearer independent judgments. These are prompt/routing findings, not evidence that the economic claims are false. |
| Relative percent is confused with native series units | PAYEMS +2 percent unit-compatible probability 0.32 (paraphrase 0.38) | The prompt explicitly allows relative percent; the model still rejects it. Unit semantics need targeted tests. |
| One amount paraphrase loses acceptance | CPI +0.2 index points: original accepted; “went up by” paraphrase unsupported probability 0.25 | Equivalent wording is not consistently handled. One run does not measure repeatability. |

All six unchanged/equal-value cases were declined. Twelve cases matched only with
Jev in the paraphrase set, one matched only with the baseline, eleven matched with
both and six with neither. This includes negative as well as positive cases.
The case-level evidence shows each reason; the implementation was left frozen
after observing these failures.

Before considering integration, review a separate set of naturally written
claims with human-checked labels, revise the gates on development data, and
evaluate the revision once on that separate set. Include adversarial units,
negation, endpoint ordering, unknown series, relative dates and multiple claims.
Expand to actual retrieval and the broader catalog only as separate tests.
Complex argument decomposition, relations between claims, ASPIC/causal validity,
ERE behavior and forecasts are **not tested by this experiment**.

## Question and API fit

Can Jev recover the same six grounding slots as our existing parser, and handle
equivalent wording that the parser does not understand?

The authenticated API works with the repository's `JEV_API_KEY`. The console is a
login UI; the public [API documentation](https://docs.typesafe.ai/api/system-one)
defines the callable endpoint. Jev uses typed judgments over supplied choices.
It does not generate an arbitrary new argument JSON tree from a requested schema.
`response_model` in the [Python SDK](https://docs.typesafe.ai/sdk/python/api/clients/sync)
validates the response shape locally. It is not a generative structured-output
parameter. We would still need to design and assemble an argument representation.

This adapter follows the documented
[pre-parsed extraction approach](https://docs.typesafe.ai/cookbooks/pre_parsed_value_extraction_cookbook):
code finds literal date, quantity and unit candidates; Jev selects their meanings
and judges whether the complete claim fits the supported task; code validates and
assembles the six slots. This remains a hybrid with limited literal recognition.
It does not demonstrate that every regex can be removed.

## Data and comparison boundary

- Baseline source: `fceab5bce295de04a3efca221a276cfe4fdb3c6c`, parser
  `fred-calculation-rules-6`. [baseline.py](baseline.py) runs the real
  `ClaimGrounder`, including its compositional fallback, in the locked ML environment.
- Primary data: unchanged
  [grounding_development.json](../../../ml/data/evaluation/grounding_development.json),
  30 reused developer-authored regression cases: 20 expected interpretations and
  10 expected abstentions. The original labels remain untouched. A misleading
  case ID such as `unsupported-8` does not determine its label.
- Supplement: [paraphrases.json](paraphrases.json), 30 agent-authored paraphrases,
  one per original case, with unchanged reference answers and explicit provenance.
  These were frozen before evaluating either method and were not chosen based on
  baseline failures. They are not independently reviewed natural claims or a
  held-out benchmark. Report their results separately.
- Every input receives the same UNRATE/PAYEMS/CPIAUCSL metadata pool, drawn from
  the project catalog. No retrieval is run, and no candidate is selected using an
  expected label. Both methods receive the same raw claim and candidate metadata.
- Target: `series_id`, `period_a`, `period_b`, `operator`, `claimed_quantity`,
  `claimed_quantity_unit`. Periods are chronological monthly observation dates;
  the operator describes the later value relative to the earlier one.
- Expected abstention means outside this task's interpretation policy, not false.
  For example, California unemployment may be supported by another catalog series;
  it cannot be substituted with national UNRATE in this three-series test.

The current application supports richer interpretations than these six slots.
The baseline adapter preserves the full `ClaimSpec` in results and marks richer
outputs `unrepresentable` when converting them would lose meaning. It does not
silently repair missing quantities or treat approximate absolute changes as exact.
This benchmark is about this narrow extraction task, not all existing capabilities.

## Frozen method

See [protocol.json](protocol.json) and [jev_adapter.py](jev_adapter.py) for the exact
policy and prompts. Every request contains twelve independent questions: six
Choice selectors and six Noul judgments. No expected answer, case ID, baseline
prediction, FRED observation or truth verdict enters the request.

The model is pinned to `jev-1.14.0`. Required positive judgments and selected-option
probabilities must reach 0.80; unsupported-qualifier probability must not exceed
0.20. Quantity questions are ignored when no magnitude is asserted. These are
predeclared routing heuristics, not thresholds calibrated on an independent set.
Requiring several gates may compound abstention. Vendor
[confidence](https://docs.typesafe.ai/confidence) is not correctness probability.

All claims stay in the denominator. Exact positive credit requires all six slots
to match. Exact negative credit requires an explicit model/parser abstention.
Provider errors, malformed responses, unattempted calls, local code rejection and
unrepresentable baseline results remain distinct failures. Accepted precision also
counts any falsely accepted negative. Candidate availability is measured separately
using references only in the scorer. A typed response is not itself a correct answer.

One live pass uses one request per claim, sequential calls, a 30-second timeout and
zero automatic retries. Authentication, quota or rate-limit errors stop remaining
calls rather than triggering a retry loop. Recorded timings measure SDK/network
wall time, not model-only inference; no cached result is counted as live latency.
Prompts and input hashes are frozen before calls, and a repeated run requires a
new output directory. Model stochasticity and run-to-run reliability remain untested.

## Reproduce

Run from the repository root. On this Windows/WSL checkout use `uv.exe` in place of
`uv`; commands below use the platform-neutral spelling. The root `.env` must have
`JEV_API_KEY`. The scripts pass it explicitly to TypeSafe and never store headers
or print the key. Do not paste it into a command or a report.

The experiment has its own [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock).
SDK 0.7.5 requires Pydantic >=2.12, whereas production contracts pin 2.11.7. The
separate environment resolves Pydantic 2.14.2 without changing production. The
baseline therefore runs in the existing ML environment and exports JSON for the
SDK environment. Both use Python 3.13; this run used 3.13.5.

```bash
uv sync --project experiments/harel/jev-grounding-2026-11-04 --locked
uv run --project experiments/harel/jev-grounding-2026-11-04 --locked python -m pytest experiments/harel/jev-grounding-2026-11-04 -q

# Optional: one small authenticated connectivity probe (a live API call).
uv run --project experiments/harel/jev-grounding-2026-11-04 --locked python experiments/harel/jev-grounding-2026-11-04/probe.py

# Choose an unused run directory; do not overwrite the first comparison.
uv run --project experiments/harel/jev-grounding-2026-11-04 --locked python experiments/harel/jev-grounding-2026-11-04/evaluate.py prepare --directory experiments/harel/jev-grounding-2026-11-04/runs/repeat-01
uv run --project ml --locked python experiments/harel/jev-grounding-2026-11-04/baseline.py --input experiments/harel/jev-grounding-2026-11-04/runs/repeat-01/cases.json --output experiments/harel/jev-grounding-2026-11-04/runs/repeat-01/baseline.json
uv run --project experiments/harel/jev-grounding-2026-11-04 --locked python experiments/harel/jev-grounding-2026-11-04/evaluate.py run --directory experiments/harel/jev-grounding-2026-11-04/runs/repeat-01
```

The runner verifies baseline input/code hashes and that production sources still
match the pinned source commit. If production changes later, use a clean checkout
of that source together with this experiment, or declare a new protocol/baseline;
do not attribute new parser behavior to the old comparison.

Local `runs/` contains full requests, responses and intermediate exports and is
ignored by Git. The selected result evidence is retained alongside this report.
Tests use fake responses to check decoding, leakage prevention and scoring, with
no credentials or network; their pass count is not model accuracy.

Validation: **31 offline tests passed**. The recorded evidence can also be checked
without credentials or a new API call:

```bash
python experiments/harel/jev-grounding-2026-11-04/verify_evidence.py
python scripts/check_data_integrity.py
```

## Documentation consulted

- [System One API](https://docs.typesafe.ai/api/system-one): endpoint, response and usage.
- [Models](https://docs.typesafe.ai/models): pinned model IDs, context and input pricing.
- [Choice](https://docs.typesafe.ai/primitives/choice) and
  [Noul](https://docs.typesafe.ai/primitives/noul): finite options and yes/no judgments.
- [Python client](https://docs.typesafe.ai/sdk/python/api/clients/sync) and
  [question types](https://docs.typesafe.ai/sdk/python/api/types/questions): SDK shape and retries.
- [Pre-parsed value extraction](https://docs.typesafe.ai/cookbooks/pre_parsed_value_extraction_cookbook),
  [date extraction](https://docs.typesafe.ai/cookbooks/date_extraction_cookbook),
  [confidence](https://docs.typesafe.ai/confidence) and
  [model limits](https://docs.typesafe.ai/model-jaggedness): extraction and interpretation limits.
