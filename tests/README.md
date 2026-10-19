# Tests

Run from the repository root. Docker Desktop must be running. The root .env is
needed by Compose interpolation; offline test containers receive no FRED key and
mock external requests. Image builds require network access on first use.

```powershell
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm rag-tests
docker compose --profile test run --build --rm ml-tests
docker compose build web
```

The separate [reranker-only CPU training environment](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/experiments/harel/semantic-grounding-2026-10/TRAINING.md)
has its own container tests:

```powershell
docker build --target tests -f experiments/harel/semantic-grounding-2026-10/Dockerfile -t antagonist-training-tests .
docker run --rm --network none antagonist-training-tests
```

These exercise frozen-data boundaries and immutable run handling without model
downloads. The separate `Reranker training environment` CI workflow runs them;
the four application CI jobs below remain unchanged. Real short training,
export and loading are recorded separately from these offline tests.

The web image runs contract drift, formatting, lint, TypeScript, Node's built-in
unit/render tests and the static production build before producing its Nginx
runtime. Use Node 22 with `npm ci` and `npm run check` inside `apps/web`.

## Frontend workflow and production-path checks

```powershell
docker build --target browser-tests -f apps/web/Dockerfile -t antagonist-browser-tests .
docker run --rm --init --ipc=host antagonist-browser-tests
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml up --build --abort-on-container-exit --exit-code-from browser
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml down --volumes
```

The first suite runs eight workflows on desktop and mobile Chromium (16 checks)
with Linux visual references and intercepted API responses. The second runs one
real browser → Nginx → FastAPI → parser/verifier smoke test with synthetic external
sources. Its separate Compose project has no host ports, live volumes or credentials.
Neither suite proves live FRED availability. Inspect intentional screenshot changes
in the pinned browser image before updating references.

The [CI workflow](../.github/workflows/test.yml) runs `offline`, `frontend-browser`,
`frontend-integration` and `frontend-security`. The last job audits npm dependencies
and scans the shipped image for high/critical vulnerabilities. The temporary
build-only advisory exception and image-update procedure are in the
[frontend maintenance guide](../apps/web/README.md#dependency-and-image-maintenance).
Release counts and validation scope are recorded in the
[October 17 update](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/frontend-integration-2026-10-17.md).
The [active reranker validation](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/reranker-active.md) records
the October 18 baseline/after counts, classifier retirement, checkpoint tests,
279 real HTTP ranking checks and unchanged live factual results. Earlier
[shadow validation](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/reranker-shadow.md) remains history.

## Test map

| Location | What actually runs |
|---|---|
| `unit/test_grounding.py` | Supported wording; reject negation, unsupported quantities, subgroups and causal claims |
| `unit/test_compositional_grounding.py` | Extended calculations, reviewed fiscal calendar, unit conversion and evidence/provenance guards |
| `../golden_dataset/test_application.py` | Original 174 sentences through the production API/parser/retriever adapter/FRED client/verifier with recorded real observations and mocked HTTP transports; the 11 unresolved coverage cases explicitly assert abstention |
| `unit/test_calculations.py` | Percent rounding, baseline guards, same-month year-over-year, complete annual means and bounded acquisition |
| `unit/test_catalog_examples.py` | All 3,000 templates across 1,000 series, synthetic arithmetic and unit-aware amounts |
| `unit/test_grounding_evaluation.py` | Development evaluation and retrieval-failure accounting |
| `unit/test_golden_evaluation.py` | Frozen raw-text scoring, label mapping, abstention/error denominators, sanitized failures and unchanged sentences |
| `unit/test_verifier.py` | Exact decimal predicates; units, geography, period, missing data and provenance checks |
| `unit/test_observations.py` | Official HTTP request, missing values, corrupt payloads, sanitized provider failures |
| `unit/test_retrieval_adapter.py` | Catalog, embedding/document policy compatibility, chunk provenance and malformed responses |
| `unit/test_reranker.py`, additional `test_rag_api.py` cases | Active/shadow/off behavior, rule/dollar-unit priority, stable ordering, file hashes, failure fallback and bounded concurrency |
| `ml/test_reranker_export.py` | Complete immutable checkpoint export and recorded-weight validation |
| `integration/test_reranker_runtime.py` | Opt-in real CPU checkpoint parity and frozen policy evaluation; skipped in ordinary CI without local weights |
| `unit/test_fred.py`, `test_cleaning.py`, `test_chroma_store.py`, `test_rag_api.py`, `test_ingest.py` | Sentence chunks, distinct-series search, full-chunk readiness and resumable ingestion |
| `contracts/` | Pydantic contracts, decimal strings, JSON schema and fixture agreement |
| `integration/test_chunked_store.py` | Real temporary Chroma with an offline fake encoder; stale-chunk replacement and distinct-series retrieval |
| `integration/test_catalog_retrieval.py` | Opt-in live checks of all 1,000 exact IDs and distinct semantic results with chunk provenance |
| `integration/test_analysis_pipeline.py` | API + real parser/verifier, with only external dependencies mocked |
| `e2e/test_claim_to_verdict.py` | Opt-in HTTP through the web proxy, real embeddings/Chroma and FRED |
| `apps/web/tests/*.test.mjs` | 66 Node unit/render checks: contracts, response mapping, request deadlines/cancellation, workflow, evidence and demo behavior |
| `apps/web/tests/e2e/` | Desktop/mobile Chromium workflows and Windows/Linux visual references; intercepted API responses |
| `apps/web/tests/integration/`, `tests/frontend_integration/` | Isolated production frontend/proxy/API smoke test with synthetic external dependencies |

Live checks require the running stack and a valid server-side FRED key:

```powershell
docker compose up --build -d
python scripts/smoke_test.py
uv run --project services/api --locked python scripts/smoke_calculations.py
$env:ANTAGONIST_LIVE_TESTS = '1'
uv run --project services/api --locked python -m pytest -q tests/e2e tests/integration/test_catalog_retrieval.py
Remove-Item Env:ANTAGONIST_LIVE_TESTS
```

For the complete frozen golden raw-text evaluation, use
`python -m scripts.evaluate_golden --reference-date 2026-10-18 --output artifacts\golden-evaluation.json`.
It requires active RAG and full live API readiness and never rewrites the dataset.
See [the golden dataset guide](../golden_dataset/README.md#evaluate-the-live-application-without-changing-labels)
for mapping, denominators and limitations. Its scoring regression tests can run
without Docker or FRED:

```powershell
uv run --no-project --with pytest==8.4.2 python -m pytest -q tests\unit\test_golden_evaluation.py
```

The live test checks current values against their arithmetic, not a hard-coded
historical value. FRED can revise observations. To explicitly save a recorded run:

```powershell
python scripts/smoke_test.py --output docs/milestones/ms2/evidence/fred-1000-live.json
```

Offline fixtures are synthetic unless explicitly identified as the recorded live
run. They never serve real API requests. Other comment-only scaffolding under
tests is still future work, not additional passing coverage.

`fixtures/reranker_parity.json` is a recorded experiment fixture: real FRED
metadata paired with frozen model outputs. It is an inference parity check, not
an independent quality benchmark. `scripts/smoke_reranker.py` separately compares
real HTTP results before/after shadow activation and exercises concurrent calls.
See the [reranker validation and commands](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/reranker-shadow.md).

`scripts/smoke_reranker_active.py` checks active HTTP order against saved real checkpoint predictions, candidate preservation, concurrency and optional pre-retirement factual comparison. Its inputs and limitations are in the active validation report.
