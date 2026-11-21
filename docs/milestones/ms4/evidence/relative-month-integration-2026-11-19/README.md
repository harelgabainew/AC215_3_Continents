# Narrow last-month integration

**Application change implemented locally, November 19, 2026. Not deployed to cloud.**
The user authorized integrating the narrow relative-date fix after completing
evaluation-tooling integration. The scope is explicit `last month`, not general
relative-language reasoning, new discussion functionality or a changed ERE profile.

## Observed before and after

| Same target input and anchor | Before live request | After live request |
|---|---|---|
| Execution | `needs_clarification` (`no_schema`) | `verified` |
| Selected periods | No executable check | `2020-05`, `2020-06` |
| Factual result | None | `SUPPORTED` |
| Original relative phrase retained | Input only | Input plus `resolved_periods` provenance |

The after request checked UNRATE 13.2 in May 2020 versus 11 in June 2020, using
the current acquisition vintage. The independent auditor confirmed the calculation.
A second fresh request also passed with the same periods. This is real local
Jev/FRED execution, not a response-file replay or fabricated model output.

The full after run attempted 32 cases: **31 matched all scored expectations** and
one returned HTTP 503. Correlated logs for that separate CH017 request show two
`fred_request_failed` events with `ConnectError`. A fresh CH017 retry passed;
its failure is retained in the original 32-request denominator. There were no
scored interpretation/arithmetic/routing mismatches among the 31 responses.
The maintained evaluator independently re-scored those same responses and retains
the failed request as incomplete. Do not describe this batch as 32/32 passing.

Both the original batch and confirmation run recorded stable RAG identity and
unchanged pinned evaluator inputs. This small sample does not establish reliability
rates, remove normal provider dependence or guarantee model selections.

Evidence:

- [Before live receipt](before-live/report.json).
- [After 32-case live run](after-live/report.json), [correlated events](after-live/logs.jsonl).
- [Maintained evaluator scores](maintained-evaluator-scores.json).
- [Confirmation requests for CH017 and CH018](confirmation-live/report.json): both passed.

## Behavior

Given `UNRATE fell from May 2020 to last month.` with reference date `2020-07-15`,
the active Jev date choices now include the original phrase `last month`, anchored
to June 2020. Jev still selects operands and calculation roles. The compiler and
FRED verifier retain their ordinary confidence, unit, eligibility and factual checks.

The internal decoded period retains its source span, reference date, time zone and
June 1–30 calendar boundaries. The existing public `claim.resolved_periods` field
shows the original expression and boundaries; response `time_context` supplies
the reference-date/time-zone provenance. No contract schema or frontend code changed.
Monthly observation dates are still selected by the existing verifier; a calendar
month is not silently converted to a daily point or monthly average.

Explicit reference dates are already local calendar dates. For omitted dates, the
API captures the local date once in the requested valid IANA zone. The candidate
builder uses that date without another conversion or a new wall-clock read.

Unsupported phrases remain outside this addition: `this month`, `last year`,
`the month before`, `last month of 2020`, `last month but one`, `next-to-last month`
and `last month-end`. A missing candidate is left for normal clarification;
the code does not invent another source operand. Existing literal-date candidates,
source ordering, candidate limits and low-confidence safeguards remain intact.

## Changed runtime modules

- [literal_dates.py](../../../../../ml/src/antagonist_ml/inference/literal_dates.py):
  bounded candidate generation with supplied calendar context and qualifier guards.
- [model_extraction.py](../../../../../ml/src/antagonist_ml/inference/model_extraction.py):
  passes context, explains relative choices only when present, retains decoded
  provenance; version `jev-source-candidates-v2-last-month`.
- [grounding_compiler.py](../../../../../ml/src/antagonist_ml/inference/grounding_compiler.py):
  publishes relative-source periods through the existing contract field; version
  `jev-separated-layers-v2-last-month`.

No production module imports the experiment or reference answer data. Historical
experimental files and receipts were not rewritten.

## Tests and historical recording boundary

**40 focused tests and 3,856 tests in the full API Docker target passed.**
The focused suite covers mixed literal/relative operands, January rollover,
leap-February bounds, timezone month boundaries, absent/invalid anchors, original
spans, repeated expressions, candidate limits, unsupported qualifiers, compiler
provenance, confidence rejection and daily-series non-snapping.

The first full run found one expected fixture-protocol mismatch: the November 4
`EDGE-047` source recording has no last-month candidate in its saved questions.
The original response/fixture bytes are preserved. Its archival test now explicitly
pins literal-only candidate generation, keeping exact question/answer matching.
It is not presented as a current relative-date replay. A new active-path test
confirms that `last month compared with the month before` still cannot compile
when the second operand is unresolved. The real-provider evidence below is separate.

Receipts: [initial fixture mismatch](docker-tests-initial.txt),
[final full Docker test run](docker-tests.txt),
[focused tests](../../../../../tests/unit/test_jev_relative_month.py).
The existing Starlette/httpx deprecation warning remained; no dependency upgrade
was bundled into this change.

```powershell
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --rm api-tests python -m pytest -q tests/unit/test_jev_relative_month.py
```

## Local execution and reproduction

The before request used the previously running API image. After tests passed,
only the local API container was rebuilt/recreated. RAG, Chroma, web and ERE
services were retained. The three changed module hashes inside the new API
container were checked against the checkout; see [container identity](after-container.json)
and [previous container identity](before-container.json).

```powershell
$env:ERE_API_URL = 'http://ere:8003'
$env:ERE_BUNDLE_PATH = './artifacts/ere/martin-pilot-2026-11-06/selection'
$env:RERANKER_MODE = 'active'
docker compose --profile ere up --build -d --no-deps --force-recreate --wait --wait-timeout 180 api
python experiments/harel/ms4-jev-evaluation-2026-11-19/run_evaluation.py --include-baseline --output artifacts/relative-month-new-run
```

This assumes the existing local dependencies, model artifacts and credentials are
configured and running. The experiment runner is an external evaluation client,
not a production dependency. Its raw responses are also checked with the newly
maintained evaluator. Output folders must be new. These are local real Jev/FRED
calls through the frontend proxy, not tests of the deployed website.

Original source snapshots are in `before-source/`; the integrated code and tests
are in `after-source/`. Input claims and expected answers were not changed to
make the result pass. Reference dates anchor interpretation, not historical FRED
vintages. The small authored suite is regression evidence, not generalization
accuracy or a guarantee for every relative-date phrasing.
