# MS4 Jev evaluation and monitoring experiment

**Experimental, November 19, 2026. No application changes or cloud deployment.**

This investigation covers four tasks: challenge cases, expanded independent
arithmetic auditing, live evaluation/failure investigation, and a monitoring
prototype. The production API, prompts, models, contracts, UI and deployment
configuration are unchanged. All new work for this investigation lives here.
The pre-existing 12-case baseline is retained in its original location.

## Measured results and decisions

| Check | Observed result |
|---|---|
| First live run | 32 requests: 12 baseline + 20 challenge cases |
| All scored expectations | 30/32: baseline 12/12, challenge 18/20 |
| Annotated graph fields | 32/32 matched; this does not score all coverage/uncertainty fields |
| Independent arithmetic | 36/36 emitted decisive calculations passed, including percentage changes |
| Interpretation field checks | 70 passed, 1 failed; thresholds/direction count as individual fields |
| Provider/request errors | 0 in this sample |
| ERE relationships | 2 completed, 3 blocked, 2 unsupported |
| Request latency | p50 3.497 s, p95 9.551 s, maximum 10.167 s; not a production SLO |
| Correlated log collection | 463 actual API/RAG/ERE events |
| Retrieval labels joined | 2 of 8 compared events; both repeat the same inflation subclaim |

**Finding 1: relative dates have a reproducible candidate-generation gap.**
CH018 uses `last month` with reference date `2020-07-15`. Both live attempts
requested clarification rather than choosing June 2020. A diagnostic control
using explicit `June 2020` passed. The current date-candidate builder omits the
relative phrase from its available choices. See [the investigation](FINDINGS_CH018.md).

**Finding 2: extraction uncertainty can change relationship routing across runs.**
CH017's two facts were supported, but `joint_relation_C1:marker` uncertainty
blocked its first relationship gate. The same input passed the gate on retry
and correctly reported ERE unsupported for year-over-year inflation. No model
fix was applied. The first mismatch remains in the original denominator; this
is repeat variability, not an improved model score. See [the investigation](FINDINGS_CH017.md).

**Finding 3: correct factual output can hide weak initial retrieval.**
For the two labeled inflation query events, CPIAUCSL was rank 6 and CPIAUCNS
absent from the first ten. The reranker operates on the first five, so recall@5
and MRR@5 were zero before and after. Later indexed reviewed-series lookup
supplied the missing CPI alternative. Six compared events lacked exact labels.
These observations do not estimate general retrieval quality or prove temporal
degradation; they identify which retrieval stages need separate measurements.

**Evaluator improvements were demonstrated and retained only here.** The original
auditor did not score percentage changes. The extension closes that gap.
Additional synthetic mutations revealed that the old evaluator could overlook
non-decisive verdict coverage, duplicate assessments, wrong required statement
IDs and broken execution/result references. The stricter experimental scorer
detects those defects. Re-scoring all saved live receipts still gives 30/32.
This is an offline evaluator improvement, not another live run or a model fix.

| Proposed promotion | Recommendation |
|---|---|
| Expanded arithmetic audit and evaluator invariants | Good candidates for maintained test tooling after review; no production behavior change needed |
| Explicit reference-date-aware `last month` candidate | Review the isolated prototype and add integration/negative tests before changing the live compiler |
| Ignore irrelevant marker uncertainty | Investigate with raw provider question evidence first; never remove the general uncertainty gate |
| Larger reranking window / new training | Measure a broader labeled retrieval set and latency first |
| Production monitoring | Prototype is useful; approve telemetry, reviewed labels, thresholds, scheduling and alert ownership before deployment |

### Saved evidence

- [First live receipts](results/live-v1/report.json), [correlated events](results/live-v1/logs.jsonl), [monitor output](results/live-v1/monitoring.json).
- [Stricter offline re-score](results/rescored-v2/report.json) and [monitor output](results/rescored-v2/monitoring.json).
- [Fresh retry of both mismatches](results/repeat-v2/report.json).
- [Explicit-date live control](results/absolute-date-control/report.json), using [post-discovery diagnostic input](diagnostic_controls.json).

Every live run recorded stable RAG identity and unchanged pinned input/source
hashes. Original reports and source snapshots were not overwritten by re-scoring.

## Start here

- [Case review](CASE_REVIEW.md): 20 new arguments and pre-execution annotations.
- [Arithmetic](ARITHMETIC.md): independent formulas, coverage and edge conditions.
- [Monitoring](MONITORING.md): operational and quality metrics, alert tests and
  exact future integration points.
- [Challenge inputs](challenge_cases.json): frozen agent-authored development
  cases, **not human-reviewed or an independent acceptance set**.
- [Evaluator](run_evaluation.py): raw-input-only HTTP requests and scored receipts.
- [Relative-date candidate prototype](relative_date_candidate.py): offline,
  UTC-only `last month` choices with explicit reference date and original spans.
  It is not connected to the live Jev decoder; no end-to-end fix is claimed.

## Validation

**46 tests passed locally and inside the existing locked API test image.**
Receipts: [local test output](validation/local-tests.txt) and
[Docker test output](validation/docker-tests.txt). These include arithmetic edge
conditions, malformed-response mutations, synthetic monitoring faults and nine
relative-date candidate tests. Synthetic fault tests are not production incidents.

The candidate date tests demonstrate that the missing June 2020 choice can be
represented while preserving source spans and anchor provenance. Full integration
still requires passing that provenance through the decoder and testing the live
path. All 322 recorded runtime/config source files remain unchanged; see
[the final boundary check](validation/boundary-check.json).

## Reproduce locally

Run in the repository root using Python's standard library and the existing
Docker application. The previous baseline's recreated stack is used; this
experiment does not deploy or mutate it. To start a fresh local stack with ERE:

```powershell
$env:ERE_API_URL = 'http://ere:8003'
$env:ERE_BUNDLE_PATH = './artifacts/ere/martin-pilot-2026-11-06/selection'
$env:RERANKER_MODE = 'active'
docker compose --profile ere up --build -d --force-recreate --wait --wait-timeout 600
```

This requires the existing root provider credentials, restored reranker weights,
and ERE bundle. Follow the repository setup instructions if they are absent;
they are not packaged in this experiment. Tests themselves need no provider keys.

```powershell
$experiment = 'experiments/harel/ms4-jev-evaluation-2026-11-19'
python -m unittest discover -s $experiment -p 'test_*.py' -v
python "$experiment/run_evaluation.py" --include-baseline --output "$experiment/results/my-new-run"
python "$experiment/collect_logs.py" --report "$experiment/results/my-new-run/report.json" --output "$experiment/results/my-new-run/logs.jsonl"
python "$experiment/monitor.py" --report "$experiment/results/my-new-run/report.json" --logs "$experiment/results/my-new-run/logs.jsonl" --retrieval-gold "$experiment/retrieval_gold.json" --output "$experiment/results/my-new-run/monitoring.json"
```

Use a new output path for each run. Evaluation exits 1 if scored expectations
fail; receipts still exist and should still be inspected by the monitor.
`--case MS4-CH-008` selects one case; omitting `--include-baseline` runs only the
20 new cases. These commands make live Jev/FRED calls against the local stack.
They do not demonstrate the deployed website or Cloud Run.

## Evidence and interpretation

The evaluation freezes cases and evaluator source hashes before requesting
analysis. Each receipt contains the real response, request ID, timings and
stage-specific scores. Returned observations are the arithmetic auditor's inputs;
the auditor does not independently download or authenticate FRED values.

`baseline_evaluator.py` is a frozen copy of the earlier evaluation script.
`run_evaluation.py` sets its repository root explicitly and extends its scoring.
The independent legacy arithmetic helper remains in `tests/argument_arithmetic.py`
and is hashed/copied into each run. No runtime code imports this experiment.

`retrieval_gold.json` was generated before live execution from annotated,
self-contained source statements, using exact query SHA-256 hashes and expected
series IDs. Rewritten queries without an exact hash match remain unscored.
Candidate ranks and final verdicts never supply the reference series labels.
Rank metrics include protected exact-ID/alias matches, so they cannot isolate
the trained reranker's benefit on natural-language retrieval.

`training_overlap.json` records normalized exact-text comparisons against the
reranker's declared development.jsonl training split. No full-input or expected
statement matches were found. This does not establish absence of paraphrase
overlap, external model exposure, or future leakage. No training occurred.

`container-identity.json` records the running images. `runtime-source-before.json`
records 322 tracked runtime/config files so their bytes can be checked after
the experiment. The prior baseline separately verified API/RAG/ERE container
source against this checkout. Source identity is not a fresh model-accuracy result.

## Promotion boundary

Useful experiment code can be proposed for the maintained evaluator/tests after
review. Application changes need a demonstrated application failure, a focused
fix and unchanged-baseline regression evidence. A successful small challenge set
does not justify prompt tuning or broader capability claims.

Production monitoring would additionally need reviewed labels, traffic-aware
thresholds, a metrics destination, scheduled evaluation, alert ownership and
explicit per-statement telemetry. This prototype reads current events and
receipts; it installs no production dashboard, scheduler or alert.

ERE outcomes here test factual gating, profile compatibility and frozen-report
delivery. They do not measure held-out forecasting, causal reasoning, calibration
or predictor-selection validity. Planning Jev functionality expansion comes
after reviewing these findings; no new discussion/agent functionality is added.
