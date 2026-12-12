# Jev, reranker and ERE: evaluation and monitoring map

**November 21 MS4 addition:** [Current progress and gaps](../milestones/ms4/documents/STATUS_MS4.md)
adds actual Discussion Live/Vertex development evaluation, durable stage logging,
CI coverage and prepared dashboard/alert definitions. This does not add a new
ERE forecast, refusal-trained model, validated independent judge or deployed quality monitor.

Source inspection: November 19, 2026. Historical measurements below retain their
original dates and scope. No training, provider evaluation or cloud deployment
was rerun to prepare this guide. Use Ctrl+P in VS Code to open the paths below.

## The distinction to explain first

**Evaluation** asks whether outputs agree with reference answers or a scientific
comparison. **Monitoring** observes behavior while the system runs: versions,
latency, failures, fallback and evidence identity. **Software tests** check
implementation behavior, often with controlled inputs. Passing thousands of
tests is not the same as an independently measured model-accuracy score.

| Component | Quality question | Runtime evidence | Main limitation |
|---|---|---|---|
| Jev | Correct statement graph and structured meaning? | Stage completion/failure, timing, calls, tokens, versions, response graph/executions | No established independent continuous production-accuracy measurement |
| Reranker | Does relevant evidence move above irrelevant candidates? | Original/proposed ranks, scores, mode/version, latency, fallback counters | Ranking relevance is not factual truth; cloud activation is separate |
| ERE | Is selection reproducible and statistically scoped correctly? | Bundle hashes, profile/sample, status, timing and selected report | In-sample selection, not validated out-of-sample forecasting or causation |

## 1. Jev

### What we evaluate

Separate three tasks:

1. Argument extraction: statements, exact text spans, assertion/negation/scope,
   shared context and directed premise/conclusion links.
2. Grounding/interpretation: selected metric, transformation, date roles, operator,
   quantity and units; schema construction and eligibility are separate checks.
3. Integrated verification: after interpretation, compare deterministic factual
   results against actual observations. This is broader than Jev-only quality.

### Datasets and reference annotations

- [golden_dataset/arguments/README.md](../../golden_dataset/arguments/README.md): authority for the argument sets.
- `golden_dataset/arguments/v1.json`: 50 agent-authored graph cases across ten
  families. There are 49 within-limit examples; the remaining case tests overflow.
- `golden_dataset/arguments/edge-v1.json`: 50 additional cases, originally split
  30 development / 20 reserved, including empty input, context and mixed structures.
- `golden_dataset/arguments/natural-v1.json`: 12 later metric-language probes,
  including two unsupported-qualifier controls.
- `golden_dataset/arguments/edge-reference-corrections-v1.json`: documented
  reference correction, kept separate from the frozen original bytes.

These are not independently reviewed, family-disjoint natural-user benchmarks.
Graph annotations describe the speaker's assertions, not their causal validity.

### Experiments, scoring code and measured results

Start with [the refined argument experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-v2-2026-11-04/README.md).
Its directory contains `evaluate_all_edges.py`, `evaluate_grounding.py`,
`evaluate_natural.py`, `results/summary.json`, evidence archive and freeze records.
The original comparison is in `experiments/harel/argument-decomposition-2026-11-04/`.

November 4 results:

- Strict complete-graph score on original ordinary cases: **33/49 -> 47/49**.
- Across original plus edge ordinary cases: **93/98**, with both overflow cases
  separately handled correctly. Reserved ordinary edges: **16/19**.
- Final reviewed-metric candidate: **70/72 supported meanings**, and **90/92 total
  outcomes**, versus **60/72** and **80/92** for the old grounder on identical inputs.
- Read [NATURAL_METRICS.md](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-v2-2026-11-04/NATURAL_METRICS.md)
  for these final numbers. That candidate was selected using observed regression
  results; there was no new untouched holdout after selection.

Do not call these numbers current deployed Jev accuracy. They evaluate dated
experiment variants and authored sets. No FRED truth checks were performed by
that interpretation experiment. Its 74 eligible schemas on the original set
are coverage, not measured accuracy: complete schema references were absent.

For a useful negative result, open
[jev-grounding-v4-2026-11-04/README.md](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/jev-grounding-v4-2026-11-04/README.md).
The richer prompt constructed many valid schemas but regressed on semantic/date
roles. Its golden final exact score was 128/174 versus the previous v3's 140/174.
The report explicitly says not to promote that richer prompt. Valid JSON or a
valid typed schema does not establish correct meaning.

### Production monitoring and regression tests

- `services/api/src/antagonist_api/extraction/jev_client.py`: logs
  `jev_stage_completed` and `jev_stage_failed`; model identity, per-call duration,
  cumulative call count and cumulative input/output tokens. Do not sum successive
  cumulative token values to estimate total usage. It also validates returned model
  identity, typed selections, usage counts, response size and time bounds.
- `services/api/src/antagonist_api/orchestration/argument_pipeline.py`:
  `argument_completed`, analysis ID, statement/result counts, elapsed time; response
  includes graph provenance, per-statement execution and warnings.
- `services/api/src/antagonist_api/logger.py`: structured correlated request logs.
  Logs do not contain every raw model answer or label the answer correct/incorrect.
- `tests/unit/test_jev_client.py`, `tests/unit/test_argument_gate.py`,
  `tests/unit/test_argument_runtime_boundary.py`,
  `tests/integration/test_argument_pipeline.py`: controlled behavior/regressions.
- [tests/fixtures/jev/README.md](../../tests/fixtures/jev/README.md): actual recorded
  provider responses used for regression replay, not a fresh accuracy benchmark.

For real integrated evidence, open
[November 4 integration record](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md):
six submissions / nine historical claims checked against independent arithmetic.
These selected smoke cases are not a representative accuracy estimate. Its note
that ERE was not implemented describes that date, before the November 6 integration.

## 2. Cross-encoder reranker

### What we evaluate

The model scores query/metadata-document pairs to rank evidence candidates.
Compare retrieval alone with reranked order using reference relevant series.
Inspect top-1 correctness, fixes and regressions, preserving candidate membership.
It does not predict SUPPORTED/REFUTED labels.

Start with [the ranking recheck](../milestones/ms2/reranker-active.md#ranking-recheck).
October 18 historical counts:

| Cohort | n | Retrieval top-1 correct | Runtime v2 policy top-1 correct |
|---|---:|---:|---:|
| Agent-authored challenge | 72 | 31 | 45 |
| Team-authored golden | 131 | 64 | 72 |
| Official excerpts | 21 | 8 | 7 |
| Same excerpts with context | 21 | 9 | 8 |
| New authored diagnostics | 28 | 17 | 24 |
| Exact-ID / reviewed-alias controls | 6 | 6 | 6 |

The model did not improve every cohort. The official/context rows overlap and
must not be pooled as independent observations. The diagnostic set informed the
real/nominal dollar policy and became development data. Recall@5 stayed unchanged
because candidate membership did not change. The policy change did not retrain
weights. This is not evidence of improved whole-application verdict accuracy.

### Where to find training and evaluation

- `experiments/harel/semantic-grounding-2026-10/TRAINING.md`: locked training
  environment, frozen data recipe and smoke/full training commands.
- `experiments/harel/semantic-grounding-2026-10/train_reranker.py`: CPU training entrypoint.
- `experiments/harel/semantic-grounding-2026-10/rag_recheck.py`: actual retrieved
  candidates and frozen-model comparison; requires off/shadow baseline candidates.
- `experiments/harel/semantic-grounding-2026-10/data/rag_recheck_queries_2026_10_18.json`: recheck queries.
- `docs/milestones/ms2/evidence/reranker-active.json`: compact recorded release evidence.
- `scripts/smoke_reranker_active.py`: compare served ordering/content against saved
  evaluated predictions; **parity**, not new independent semantic accuracy.
- `tests/integration/test_reranker_runtime.py`, `tests/fixtures/reranker_parity.json`:
  opt-in real-checkpoint checks; distinguish these from mocked ordinary unit tests.
- `tests/unit/test_reranker.py`: protected matches, stable ordering and fallback behavior.

### What we monitor at inference time

Open `services/rag_api/reranker.py`, especially `status`, `observe`, `apply`.

- Mode: active, shadow or off; loaded model and policy identity.
- In-memory outcome counters: compared, failed, unavailable, skipped and busy.
  They are process-local and reset with the process, not a durable fleet-wide time series.
- `reranker_active` or `reranker_shadow`: original/proposed order, actual model
  scores, query hash, latency and outcome when comparison is attempted.
- Per-candidate provenance: status, score, original rank, resulting rank and versions.
- Fallback retains ordinary retrieval order; missing/busy/skipped paths do not all
  emit the same comparison event. Do not treat missing events as proof of off mode.

`services/rag_api/api.py` exposes `/ready` status and logs `search_completed` with
query hash/length, top-k, candidate IDs/distances, retrieval and rerank timing.
Its result list is logged after the reranker hook. Request logging adds status,
duration and correlation ID. A relevance score is never a calibrated truth probability.

The cloud Pulumi default is off (`services/rag_api/pulumi/index.js`), and the
November 11 cloud record had no trained checkpoint enabled. Confirm current
runtime evidence before claiming active reranker monitoring on the deployed site.

## 3. ERE statistical model

### What is evaluated now

We reproduced the notebook's method on identical frozen inputs, validated data
transformations and statistical-selection behavior, and checked serving/integration.
This is not held-out predictive evaluation.

Read [stage 1](../milestones/ms3/evidence/ere-stage1-2026-11-06/README.md) and its
`selection-report.json`, `notebook-parity.json`, `snapshot-manifest.json` and
`run-manifest.json`.

The November 6 record reports seven FRED series, 309 source months per series,
and 302 common fitted rows after transformation/lag warmup. The package and
original notebook matched coefficients, candidate-lag BICs and removal BICs.
Both selected three lags; final BIC was **470.45021472689757**. CPI, oil and retail
sales were removed; industrial production, policy rate and business loans remained.

BIC compares candidate fits on a common sample while penalizing complexity;
lower values guide this selection. It is not percent accuracy, a causal test or
an out-of-sample forecast score. Removing CPI does not disprove a causal relation.

### Scientific implementation and tests

Under `ml/src/antagonist_ml/ere/`:

- `history.py`: acquisition, bounded requests, raw observation preservation and hashes.
- `features.py`: monthly continuity, ADF-based transformation policy, finite/nonconstant
  inputs and percentage-change validity.
- `selection.py`: comparable lag candidates on identical rows, BIC-guided block
  removal, retained target lags, singularity and residual-degree-of-freedom checks.
- `runner.py`: configuration, snapshot/selection execution and provenance.
- `artifacts.py`: bundle validation and integrity checks.

Tests: `tests/ml/test_ere_history.py`, `test_ere_features.py`,
`test_ere_selection.py`, `test_ere_runner.py`, `test_ere_artifacts.py`.
Use the locked scientific extra and commands in `ml/README.md`; the API
environment intentionally does not install the entire scientific stack.

### Model serving, monitoring and integration

- `services/ere/src/antagonist_ere/main.py`: `ere_bundle_loaded` logs profile/run/hash;
  `ere_bundle_unavailable` reports loading failure; `ere_request_invalid` reports
  invalid envelopes; `ere_analysis_completed` records analysis/link/profile/status/code.
- `/api/v1/ready`: validated loaded bundle identity. `/api/v1/capabilities` explicitly
  states frozen diagnostic mode, no forecasting and no causal identification.
- `services/ere/src/antagonist_ere/logger.py`: correlated request status and timing.
- `services/api/src/antagonist_api/ere_client.py`: `ere_request_completed`, bounded
  optional-service calls and response validation.
- `packages/contracts/src/antagonist_contracts/ere_mapping.py` plus
  `tests/unit/test_ere_adapter.py`: exact supported metric/profile mapping.
- `tests/unit/test_ere_client.py`, `tests/ere/test_service.py`,
  `tests/integration/test_argument_ere.py`: contract, failure and gate behavior.
- `scripts/smoke_ere.py`: standalone live HTTP service checks.
- `scripts/smoke_argument_ere.py`: live integrated Jev/RAG/FRED/gate/ERE check.
- [Stage 3 evidence](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md):
  separates offline/synthetic tests from a real-provider browser run. It records
  two supported facts, passed gate and a completed frozen report. Not model accuracy.

The UI exposes sample window, transformations, controls, lags, BIC history and
run/snapshot/report identities. This lets a reviewer inspect the model output
and provenance; it does not establish current drift detection or scientific validity.

### What is still missing

No recorded held-out rolling forecast comparison, calibrated prediction intervals
or causal identification is established by these ERE reports. Those require
separate temporal evaluation and baselines. A successful Vertex snapshot/select/
validate pipeline proves execution/artifact production, not predictive quality.

## 4. Whole-application golden evaluation is a separate layer

[golden_dataset/README.md](../../golden_dataset/README.md) explains the 174
team-authored single-claim examples. `golden_claims.jsonl` contains frozen labels;
`checks.jsonl` holds reference specifications. Neither feeds answers to production.

- `scripts/evaluate_golden.py`: submits original texts to the application, compares
  returned labels, and records exact matches, abstentions, request errors and
  runtime identities. It now reaches Jev, but this does not retrospectively turn
  old scores into Jev scores.
- `golden_dataset/test_application.py`: historical MS2 reference regression with
  recorded observations; does not measure current Jev extraction.
- `golden_dataset/verify_claims.py`: label-writing provider revalidation. Do not
  run it to silently change labels during frozen-label application evaluation.

Recorded October 18: 163/174 exact matches. October 20: 159/174, including four
provider errors and eleven outside-catalog label mismatches. Both precede the new
Jev argument integration and use reused development data. Keep errors and
abstentions visible; never claim a test-pass count equals label accuracy.

The live evaluator requires the local unauthenticated application and a ready
active reranker; it does not attach a Firebase token to the hosted deployment.

## 5. What to show during Q&A

1. Start with one reference dataset and the corresponding evaluation report.
2. Show scoring code: exact graph/meaning for Jev, ranking recheck for MiniLM,
   notebook parity and selection report for ERE.
3. State the date, denominator, data origin and known weaknesses before quoting scores.
4. Show runtime code/logs separately: Jev stage events, reranker outcomes and ERE
   identity/status. Correlate one request across services.
5. Show the browser's result for facts/calculations and optional ERE context.

`scripts/trace_analysis.py --live` is an on-demand cloud log viewer, not an
automated model-quality dashboard. No implemented continuous correctness scoring,
quality-drift alerting or completed W&B experiment tracking is established by the
inspected evidence. Proposed monitoring/evaluation work in MS3/MS4 plans must not
be presented as already running.

Suggested spoken answer:

> We evaluate each component on its own task. Jev is checked for extraction and
> structured interpretation, the reranker for evidence ordering, and ERE for
> reproducible statistical selection on frozen data. We separately test the full
> application's factual outputs. At runtime we log model stages, versions,
> timings, failures and fallbacks, with request IDs linking services. Our current
> limitations are independent semantic holdouts, continuous quality monitoring,
> and held-out ERE forecasting; a healthy service is not evidence of model accuracy.
