# MS4 first Jev argument baseline

**November 19, 2026.** Development regression evaluation of the current
single-person argument application. This starts W6's baseline work; it does not
complete discussion evaluation, independent human review, or the full MS4 plan.
No team ownership assignment is inferred.

## What was implemented

`scripts/evaluate_arguments.py` is a standard-library, graph-aware evaluator that
calls the real local frontend proxy's `/api/v1/analyze` endpoint. Production does
not import this evaluator or its reference data. It uses the existing independent
rational-arithmetic auditor in `tests/argument_arithmetic.py`; this tests emitted
calculations against returned observations, not provider authenticity.

The frozen default selection has 12 cases:

- Existing edge development cases: EDGE-002, 011, 021, 031, 042, 043, 044, 046.
- Existing natural-language cases: NAT-001 and NAT-011.
- Existing linked argument: ARG-006.
- ERE-RECEIPT-001: a new regression wrapper around the previously recorded
  November 6 input/graph, stored in `golden_dataset/arguments/ms4-ere-regression.json`.

It covers no factual claims, one/two/three claims, missing dates, shared dates,
shared subjects, negated alternatives, natural metric wording, unsupported
population, a refuted-premise gate and eligible ERE context. The ERE wrapper
expects report completion in this explicitly enabled local configuration.
It is receipt-derived, not independently annotated ground truth.

Existing golden files and labels were not modified. Reference answers are never
sent to the API: requests contain only text, input type, reference date and UTC
time zone. Each case retains its existing reference date; actual FRED acquisition
uses the current vintage and may reflect revisions.

## Reproduce

From the repository root, with Docker Desktop running and existing backend keys,
reranker weights and the frozen ERE bundle available:

```powershell
$env:RERANKER_MODE = "active"
$env:ERE_API_URL = "http://ere:8003"
$env:ERE_BUNDLE_PATH = "./artifacts/ere/martin-pilot-2026-11-06/selection"
docker compose --profile ere up --build --force-recreate -d --wait --wait-timeout 600
```

Then the evaluation is one command, using a new output directory each time:

```powershell
python -m scripts.evaluate_arguments --output artifacts/ms4-baseline-new
```

For a targeted repeat, append `--case EDGE-043` (repeat `--case` for more cases).
The report records the selected IDs so this cannot silently appear as a full run.
The evaluator requires active, available reranking and successful API readiness.
It does not support the hosted Firebase-authenticated endpoint as configured.

Each run saves `report.json`, an evaluator source snapshot and the arithmetic
auditor snapshot. Reports include original requests, complete responses,
request IDs, source-data hashes, evaluator/auditor hashes, dependency-lock hashes,
commit identity, timings and before/after RAG identity. A report is checkpointed
after each case. Existing output directories are rejected. No original golden
dataset, model artifact or production prompt is rewritten.

Exit zero means every attempted case passed its **scored** checks and the observed
RAG/data identities stayed stable. It does not imply all possible interpretations,
numerical operations or model-quality dimensions were evaluated.

## Scoring boundaries

| Stage | Check | Limit |
|---|---|---|
| Extraction | Exact annotated statement fields, ordering, links and disjunction | Authored/reused labels; semantic completeness is not independently certified |
| Interpretation | Existing annotated series, transforms, periods, kind, operator and expected skip/clarification | Unannotated meanings are not credited as accurate; selected cases do not cover every schema field |
| Verification | Independent supported-operation arithmetic and verdict comparison | Compare/cross/value only; other operations explicitly unscored; observations are returned evidence |
| Routing | Statement/execution/result ownership, relationship coverage, passed-gate facts, ERE gate prerequisite | Invariants, not exhaustive causal/relationship assessment |
| ERE regression | Expected completion for the compatible receipt-derived example | Frozen diagnostic retrieval, not forecast or causal accuracy |

HTTP errors, response/scoring errors and per-statement provider errors remain
visible. Denominators include every attempted case. A missing execution or a
verified statement without a result is not silently accepted. Scored arithmetic
errors fail; unsupported auditor operations are separately labelled unscored.

## Startup issue and evidence identity

The initial `up --build` restarted existing containers. Image inspection found
that the old running ERE container referenced an unavailable local image object.
The first two exploratory evaluations passed their scored checks but are **not
the checkout-verified acceptance baseline**. They remain under ignored
`artifacts/ms4-baseline-2026-11-19-initial/` and `...-final/`.

The stack was explicitly recreated from newly built images. Sanitized container
identity evidence records API/RAG/ERE source comparisons: 98, 16 and 66 files,
respectively, all matching local bytes. The web image identity is recorded;
compiled frontend assets were not reverse-mapped to source files.
This is a runtime-reproduction correction, not a change to model behavior.

The selected baseline is the subsequent rebuilt-stack run. See the recorded
results below and `report.json`; preliminary runs are not substituted for it.

## Evaluator tests

```powershell
python -m unittest tests.unit.test_argument_evaluation -v
docker compose --profile test run --build --rm api-tests python -m pytest -q tests/unit/test_argument_evaluation.py
```

Ten tests passed locally and in the locked API Docker test image. They cover
answer-free request construction, graph extra-statement detection, wrong periods,
wrong arithmetic, missing executions/results, ERE gate violations and retaining
HTTP errors in the denominator. These are evaluator tests, not model accuracy.
The new `tests/fixtures/jev/ms4-evaluator-response.json` is a byte copy of the
November 11 cloud receipt, used only in those offline tests.

## Next work

Use this baseline before interface/prompt changes, expand failure-oriented cases,
and obtain independently reviewed data before claiming generalization. The
current 12-case selection cannot justify prompt tuning or a model-accuracy claim.
Discussion remains outside this single-person argument baseline. Broader coverage,
more independent arithmetic operations, repeatability measurements and backend
coverage measurement remain separate work.

## Recorded rebuilt-stack result

Run: `2026-11-19T16:05:48.039143+00:00` to `2026-11-19T16:06:51.979637+00:00` (UTC).

| Measure | Result |
|---|---:|
| Requests attempted / scored | 12 / 12 |
| Exact annotated graphs | 12 / 12 |
| Annotated interpretation checks | 16 passed |
| Supported-operation arithmetic audits | 14 passed |
| Arithmetic operations outside auditor coverage | 1 unscored |
| Request/scoring errors and per-statement provider errors | 0 |
| Cases passing all scored checks | 12 / 12 |

| Case | Execution statuses | ERE status | Seconds |
|---|---|---|---:|
| EDGE-002 | no claims | no relationship | 0.241 |
| EDGE-011 | verified | no relationship | 3.468 |
| EDGE-021 | verified, verified | no relationship | 5.965 |
| EDGE-031 | verified, verified, verified | no relationship | 8.224 |
| EDGE-042 | needs_clarification, needs_clarification | no relationship | 2.538 |
| EDGE-043 | verified, verified | no relationship | 6.502 |
| EDGE-044 | verified, verified | no relationship | 5.676 |
| EDGE-046 | skipped, skipped | no relationship | 1.578 |
| NAT-001 | verified | no relationship | 8.533 |
| NAT-011 | needs_clarification | no relationship | 1.757 |
| ARG-006 | verified, verified | blocked | 9.856 |
| ERE-RECEIPT-001 | verified, verified | completed | 5.565 |

The unsupported arithmetic operation is the CPI percentage-change check in the ERE example. Its returned verdict and report are preserved, but the independent auditor does not score that operation. Both the failed-gate example and completed ERE example behaved as expected. RAG model/catalog identity was stable before and after; all pinned input hashes were unchanged.

The completed run did not expose a reproducible application-model bug in this selection. No production prompt, model or verifier was changed to manufacture an improvement. The concrete correction was recreating and identifying the local containers before accepting the baseline.

[Full responses and scores](report.json) ? [Container/source identity](container-identity.json) ? [Evaluator source snapshot](evaluator-source.zip) ? [Evidence hashes](evidence-hashes.json)
