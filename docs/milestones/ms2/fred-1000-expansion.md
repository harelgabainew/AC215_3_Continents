# Expansion to 1,000 FRED series

> **Historical expansion record — October 15, 2026.** The one-document index, two-point-only acquisition, contract 0.3.0 and remaining-work list below describe this release. Later chunking and compositional verification extended it. See the [current architecture](../../architecture/current-technical-architecture.md) and [API guide](../../../services/api/README.md) for implemented behavior; the original counts and results remain unchanged.

Implemented 2026-10-15 on `feat/unrate-first-example`, building on the initial
UNRATE slice. Harel explicitly authorized executable series-ID examples for
all 1,000 series, with natural-language aliases limited to the first three.

## Implementation

The official FRED popularity search returned 1,000 unique metadata records:
502 monthly, 190 quarterly, 159 daily, 83 annual, 64 weekly, and two marked
not applicable. The catalog includes the original titles, units, frequency,
seasonal adjustment, notes, source update information and first/last observation
dates. It contains no numerical observation values.

All 1,000 records were indexed using Martin's pinned embedding model; the
verified embedding matrix has shape 1,000 x 768. A metadata SHA-256 identifies
a separate collection so the previous one-series index is retained.

There are three generated templates per series (3,000 total). They use the
metadata's first and last observation dates and have series/date/operator
grounding labels. Their verdict is null and observations_fetched is false.
These are executable claim templates, not facts or a completed training set.

The API fetches exactly two observations, each with start=end for the requested
date. The second request uses the realtime interval returned by the first,
avoiding mixing provider dates across midnight. Values are not persisted.
Missing observations abstain; provider errors return 503.

UNRATE, PAYEMS and CPIAUCSL have reviewed natural-language names and magnitude
units. PAYEMS converts jobs to thousands of persons explicitly. CPI uses index
points, not inflation percentages. The generic verifier allows negative values
for series such as yield spreads and deficits; bounds are series-specific.

Contract v0.3.0 adds claimed_quantity_unit. Parser: fred-point-rules-2; verifier:
exact-points-2; catalog policy: fred-points-2.

## Retrieval finding

Expanding the index exposed a real regression: semantic Top-5 retrieval missed
UNRATE for several original examples and missed one CPI case. The 30-case
development evaluation initially had 80% exact grounding accuracy and 66.7%
Recall@5 on supported claims.

Reviewed aliases now receive explicit priority, while semantic neighbors retain
their own distances. Explicit series IDs use exact index lookup. Match types
are disclosed, so these rule-assisted results are not presented as raw neural
retrieval quality.

[Before alias priority](evidence/grounding-before-alias-priority.json) and
[after](evidence/grounding-development.json) preserve both results.
All 30 development cases now pass. This is a regression result on known
rules/templates, not held-out model performance. No model was trained.

## Validation evidence

- API/unit/contract/integration suite: 3,128 passed in Docker, including all
  3,000 generated examples executed with explicitly synthetic numeric evidence.
- RAG/ingestion suite: 27 passed in Docker.
- Frontend: 30 tests plus TypeScript and production build passed.
- Live index test: every one of the 1,000 IDs retrieved the correct metadata.
- Live numerical smoke check: 13 direction comparisons across seven series,
  six true/false magnitude checks and three semantic abstentions.
- Docker rebuild/restart reuses the completed metadata index.

[Recorded numerical responses](evidence/fred-1000-live.json) cover UNRATE, PAYEMS,
CPIAUCSL, DGS10, ICSA, GDPC1 and FYFSD. They include monthly, daily, weekly,
quarterly and annual/fiscal-year dates. The initial attempt to use January 1 for
FYFSD correctly abstained: exact fiscal observation dates matter. The successful
annual example uses the dates in FRED metadata.

May -> June 2024 in the recorded run:
UNRATE +0.2 percentage points; PAYEMS +87 thousand persons; CPIAUCSL -0.131
index points. Historical values may be revised.

No claim is made that live numeric observations were fetched for every series.
All IDs were checked in the live index, all templates were checked offline,
and seven representative series were exercised against FRED. UI validation uses
component tests/build and HTTP through Nginx, not browser-driven visual QA.

## Reproduce

```powershell
docker compose up --build -d
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm rag-tests
docker compose build web
python scripts/smoke_test.py --output docs/milestones/ms2/evidence/fred-1000-live.json
uv run --project services/api --locked python scripts/evaluate_baseline.py --live-retrieval
$env:ANTAGONIST_LIVE_TESTS = '1'
uv run --project services/api --locked python -m pytest -q tests/integration/test_catalog_retrieval.py tests/e2e
Remove-Item Env:ANTAGONIST_LIVE_TESTS
```

## Remaining work

Broader natural-language parsing, percentage-change/aggregation calculations,
held-out human-authored evaluation and a trained grounding baseline remain
separate work. The generated families are grouped by series and are not a
ready-made train/test split; multiple independently labeled wording/date
families are needed before meaningful model evaluation.
