# Evaluation integration: before and after

**Implemented in maintained evaluation/test tooling, November 19, 2026.**
The user authorized integration of the evaluated arithmetic and scoring improvements,
with testing before and after. No model, prompt, application, deployment, relative-date
handling or production-monitoring change was included. Nothing was pushed.

## Result

| Same-input comparison | Before | After |
|---|---:|---:|
| Saved baseline cases meeting scored expectations | 12/12 | 12/12 |
| Independently audited numerical checks | 14 | 15 |
| Unscored arithmetic checks | 1 | 0 |
| Six synthetic malformed/incomplete responses incorrectly accepted | 6 | 0 |
| Existing API Docker test target | 3,784 passed | 3,816 passed |
| Focused local evaluator/auditor tests | 10 passed | 42 passed |

The six mutations change the displayed percentage result, replace a verdict with
an unscored evidence abstention, duplicate a relationship, omit a required premise,
break a result reference, or change its resolved text. Rejecting full acceptance
of the abstention means the audit is incomplete, not that the abstention is wrong.

The saved 32-case challenge run was also re-scored with the maintained code:
**30/32 matched, with 36/36 emitted decisive calculations audited successfully**.
The original relative-date interpretation mismatch and uncertainty-driven routing
mismatch remain visible. No expectations were changed to improve the outcome.
Quantified interpretation fields are now checked together per annotated statement;
the experiment counted some additional fields separately, so interpretation-count
totals are not directly interchangeable.

All replay comparisons are **offline use of the same saved responses**, not fresh
Jev/FRED calls, a new live/cloud test, or improved model accuracy. They isolate
the evaluator change from provider variability. API Docker tests use existing
offline fixtures and mocks. One existing Starlette/httpx deprecation warning
appeared before and after.

## Integrated files

- [Maintained evaluator](../../../../../scripts/evaluate_arguments.py): explicit
  unsupported/non-decisive arithmetic coverage, annotated execution/relationship
  expectations, quantified interpretation fields, graph-derived required IDs,
  duplicate/result-link checks and passed-gate structure/eligibility checks.
- [Independent auditor](../../../../../tests/argument_arithmetic.py): exact rational
  percent, percentage-point, absolute and ambiguous percent/point change checks;
  preserves the legacy compare/value/cross functions and public `rounded()` API.
- [Arithmetic regression tests](../../../../../tests/unit/test_argument_arithmetic_changes.py)
  and [evaluator safeguards](../../../../../tests/unit/test_argument_evaluation_safeguards.py),
  alongside the original evaluator tests.
- [ERE fixture](../../../../../tests/fixtures/jev/ms4-ere-response.json): extracted
  unchanged JSON response from the baseline receipt, with provenance in its fixture README.

The tests are collected by the existing API Docker/CI test configuration. No CI
run or remote publication is claimed. Maintained code does not import experiments.
The personal experiment's files, reports, labels and source snapshots were preserved.

## Reproduce

From the repository root:

```powershell
python -m unittest tests.unit.test_argument_evaluation tests.unit.test_argument_evaluation_safeguards tests.unit.test_argument_arithmetic_changes -v
docker compose --profile test run --build --rm api-tests
python docs/milestones/ms4/evidence/evaluation-integration-2026-11-19/compare.py --output artifacts/evaluator-comparison-new.json
```

`compare.py` evaluates preserved baseline responses and applies the six synthetic
mutations. It refuses to overwrite its output. Ensure the output's parent directory
exists. Before-source snapshots are archival, not a second installed evaluator.

For a separate fresh live baseline, with the configured stack and providers running:

```powershell
python -m scripts.evaluate_arguments --output artifacts/evaluation-live-new
```

The CLI keeps the same 12-case selection. It exits nonzero on scored failures,
missing arithmetic coverage, request errors or changed pinned inputs/runtime
identity. It saves responses and source identities before returning failure.

## Evidence

- [Before scores and mutations](before.json), [after scores and mutations](after.json):
  identical original receipt SHA-256; separate evaluator/auditor identities.
- [After challenge replay](after-challenges.json): retains the original live receipt
  and authored dataset hashes; no new reference answers.
- [Before Docker output](before-docker-tests.txt), [after Docker output](after-docker-tests.txt),
  [before local test output](before-local-tests.txt), [validation summary](validation.json).
- `before-source/` and `after-source/`: preserved implementation snapshots.
- [Boundary validation](boundary-check.json): all 322 recorded runtime/config files
  unchanged, and all original personal-experiment evidence hashes still match.

## Limits and next decision

This is selected-field regression scoring, not complete Pydantic response-schema
validation. Numerical coverage completeness does not certify that every semantic
field has an independent label. Arithmetic audits returned observations, not FRED
authenticity. Current labels remain development/regression evidence, not a human-
reviewed holdout or population accuracy estimate.

Relative dates, uncertainty-policy changes, reranker experiments and deployed
monitoring remain outside this integration. Broader Jev functionality planning
can proceed with these stronger checks in place.
