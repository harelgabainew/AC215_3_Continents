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

The web image runs Vitest and TypeScript/build checks before producing its Nginx runtime.
Alternatively run `npm test` and `npm run build` inside `apps/web`.

| Location | What actually runs |
|---|---|
| `unit/test_grounding.py` | Supported wording; reject negation, unsupported quantities, subgroups and causal claims |
| `unit/test_calculations.py` | Percent rounding, baseline guards, same-month year-over-year, complete annual means and bounded acquisition |
| `unit/test_selector.py`, `test_training_dataset.py` | Artifact compatibility, semantic scope, model/API integration, source labels and split leakage |
| `ml/test_training.py` | Real sklearn training and portable softmax parity |
| `unit/test_verdict_model.py`, `ml/test_verdict_training.py` | Four-class labels, exact features, split leakage, real tree training/export parity, parser checks and shadow-mode isolation |
| `unit/test_catalog_examples.py` | All 3,000 templates across 1,000 series, synthetic arithmetic and unit-aware amounts |
| `unit/test_grounding_evaluation.py` | Development evaluation and retrieval-failure accounting |
| `unit/test_verifier.py` | Exact decimal predicates; units, geography, period, missing data and provenance checks |
| `unit/test_observations.py` | Official HTTP request, missing values, corrupt payloads, sanitized provider failures |
| `unit/test_retrieval_adapter.py` | Catalog, embedding/document policy compatibility, chunk provenance and malformed responses |
| `unit/test_fred.py`, `test_cleaning.py`, `test_chroma_store.py`, `test_rag_api.py`, `test_ingest.py` | Sentence chunks, distinct-series search, full-chunk readiness and resumable ingestion |
| `contracts/` | Pydantic contracts, decimal strings, JSON schema and fixture agreement |
| `integration/test_chunked_store.py` | Real temporary Chroma with an offline fake encoder; stale-chunk replacement and distinct-series retrieval |
| `integration/test_catalog_retrieval.py` | Opt-in live checks of all 1,000 exact IDs and distinct semantic results with chunk provenance |
| `integration/test_analysis_pipeline.py` | API + real parser/verifier, with only external dependencies mocked |
| `e2e/test_claim_to_verdict.py` | Opt-in HTTP through the web proxy, real embeddings/Chroma and FRED |
| `apps/web/src/**/*.test.*` | API failure mapping, verdicts, synthetic states and recorded real response rendering |

Live checks require the running stack and a valid server-side FRED key:

```powershell
docker compose up --build -d
python scripts/smoke_test.py
uv run --project services/api --locked python scripts/smoke_calculations.py
$env:ANTAGONIST_LIVE_TESTS = '1'
uv run --project services/api --locked python -m pytest -q tests/e2e tests/integration/test_catalog_retrieval.py
Remove-Item Env:ANTAGONIST_LIVE_TESTS
```

The live test checks current values against their arithmetic, not a hard-coded
historical value. FRED can revise observations. To explicitly save a recorded run:

```powershell
python scripts/smoke_test.py --output docs/milestones/ms2/evidence/fred-1000-live.json
```

Offline fixtures are synthetic unless explicitly identified as the recorded live
run. They never serve real API requests. Other comment-only scaffolding under
tests is still future work, not additional passing coverage.
