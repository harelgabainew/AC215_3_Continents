# Test guide

Choose the smallest check that exercises the change, then run the full release gates before publishing. Run the commands below at the repository root with Docker, uv and just installed. The first build needs network access for locked dependencies.

## Testing strategy

| Question | Command | What the result establishes |
| --- | --- | --- |
| Does the application boot without credentials? | `just up` then `just smoke` | Browser-facing stack, worker, stored examples and persistence with fixture inputs |
| Are backend and frontend checks passing? | `just test` | Six locked backend lanes and the frontend quality gate |
| Can the built frontend talk to the API? | `just test-e2e` | Browser workflows, visual checks, Nginx proxy and isolated API/ERE integration |
| Does the deployment program create the expected resources? | `just test-infra` | Mocked Pulumi resource graphs. Cloud permissions and live connectivity require separate verification. |
| Are the two training paths covered? | `just test-training` and `just test-training-pipeline` | Original training recipe and separate Vertex pipeline checks without paid training |
| Are data paths and bytes registered? | `python scripts/check_data_integrity.py` | Manifest checks for eligible tracked and non-ignored local files |
| Are the local quality gates passing? | `just check-all` | Lint, test registration, live Compose configuration, backend, web and infrastructure |

Use `just teardown` to stop the offline example without deleting volumes. [Live-provider tests](e2e/README.md) are opt-in. Passing the example stack cannot establish live accuracy or hosted availability.

## Lint, test lanes and local gates

[The lane registry](../scripts/test_lanes.py) assigns tests to the appropriate locked environment. Run `just test-lanes` after adding a test. Use `just lint` for Python style. [Ruff settings](../ruff.toml) include the documented exception for the metadata exploration notebook.

| Command | Focus |
| --- | --- |
| `just test-api` | API, shared contracts, reasoning, verification and job handling |
| `just test-rag` | Retrieval, ingestion, catalog and ranking behavior |
| `just test-ml` | ML package checks |
| `just test-ml-ere` | Statistical preparation and modeling |
| `just test-ere` | Report service and its interfaces |
| `just test-ere-pipeline` | Pipeline components with isolated dependencies |

## Backend coverage and Discussion infrastructure

`just coverage` measures the API, RAG and ERE serving code together. [The combiner](../scripts/combine_backend_coverage.py) requires compatible reports and a **70%** backend line-coverage floor. Shared code, web and Pulumi reports provide additional information. They cannot make up for backend coverage below the threshold.

[CI](../.github/workflows/test.yml) runs all areas on push. Pull requests use path filters, with browser-to-API integration on every PR. The final `tests-passed` job aggregates the results. Exact run links and measured coverage belong in [submission evidence](../docs/milestones/ms5/README.md).

The worker tests exercise owner identity, idempotent dispatch, stage budgets, cancellation, source preservation and partial reports. The [reconciliation tests](unit/test_discussion_worker_routes.py) simulate a near-expiry metadata credential followed by either a fresh or still-unusable token. [Infrastructure tests](../infra/gke-apps/pulumi/tests/) verify the resources independently of cloud runtime.

## Pulumi program tests

`just test-infra` runs the mocked programs listed in the [recipe](../justfile). They cover the application services, Firebase, data, CI, GKE foundation and workloads, and Vertex training infrastructure. Mocks test resource configuration and relationships. They cannot verify cloud credentials, a live rollout or alert delivery.

## Frontend workflow and production-path checks

The [web suite](../apps/web/README.md#validation) uses the locked browser environment and reviewed screenshot baselines. The [integration stack](frontend_integration/compose.yaml) exercises a built UI, the proxy and application routes under controlled conditions. CI also checks the [offline profile](../demo/offline/README.md) with saved Claim and Discussion results. A visual baseline update is a reviewable change.

## Post-deploy smoke checks

[Service smoke checks](../scripts/post_deploy_smoke.py) verify configured endpoints. [GKE checks](../infra/gke-apps/pulumi/post-deploy.sh) wait for rollouts and probe public API behavior and internal readiness. Check the [worker through the gateway](../infra/runbooks/gke-alerts.md) and verify authenticated jobs and reload separately. Retry success alone does not prove continuous reachability.

## Offline ERE checks

Use the ML, ERE service and pipeline lanes above. Keep [frozen pilot inputs](../docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md) in their expected directory. [ERE](../services/ere/README.md#verification) separates offline calculations from requests that need FRED. A correct fit on a fixture does not establish out-of-sample predictive performance.

## Argument evaluator checks

Keep the [golden cases](../golden_dataset/README.md) separate from training. The [Discussion acceptance set](../golden_dataset/discussions/acceptance-v1/README.md) has a separate review and overlap protocol. Use [the evaluator guide](../scripts/README.md) to distinguish live runs, recorded responses and arithmetic tests.

## Test map

| Directory | Purpose |
| --- | --- |
| [Unit](unit/README.md) | Isolated interpreters, adapters, state transitions and validation |
| [Contracts](contracts/README.md) | Model, schema and example compatibility |
| [Integration](integration/README.md) | Connected application components with controlled dependencies |
| [Browser integration](frontend_integration/) | Built web application through the proxy and API |
| [Machine learning](ml/) | Statistical models and ERE behavior |
| [Reference](reference/README.md) | Historical behavior retained for comparison |
| [End to end](e2e/README.md) and [smoke](smoke/README.md) | Opt-in running-stack checks |

<details>
<summary>Selected tests and the boundaries they cover</summary>

| Location | What actually runs |
|---|---|
| `unit/test_share_preview_gateway.py` | Temporary preview authentication, route restrictions, input bounds, readiness cache, concurrency/quota limits, cancellation and sanitized upstream failures |
| `unit/test_grounding.py` | Historical MS2 reference parser: supported wording; reject negation, unsupported quantities, subgroups and causal claims |
| `unit/test_compositional_grounding.py` | Historical MS2 reference interpretation: extended calculations, reviewed fiscal calendar, unit conversion, evidence/provenance guards and abstention before fetching when quantities would otherwise be discarded |
| `unit/test_time_grounding.py` | Shared calendars and historical MS2 reference grounding: time-zone/DST boundaries, relative periods, completed observations and ambiguous-period abstention |
| `../golden_dataset/test_application.py` | Original 174 sentences through explicit historical API/parser/retriever references and shared FRED/verifier code with recorded real observations and mocked HTTP transports; the 11 unresolved coverage cases explicitly assert abstention |
| `unit/test_calculations.py` | Percent rounding, baseline guards, same-month year-over-year, complete annual means and bounded acquisition |
| `unit/test_catalog_examples.py` | All 3,000 templates across 1,000 series, synthetic arithmetic and unit-aware amounts |
| `unit/test_grounding_evaluation.py` | Development evaluation and retrieval-failure accounting |
| `unit/test_golden_evaluation.py` | Frozen raw-text scoring, label mapping, abstention/error denominators, sanitized failures and unchanged sentences |
| `unit/test_verifier.py` | Exact decimal predicates; units, geography, period, missing data and provenance checks |
| `unit/test_observations.py` | Exact HTTP requests, missing values, corrupt payloads, sanitized failures and the narrow current-only FRED retry while requiring the original realtime interval |
| `unit/test_api_logging.py`, `unit/test_rag_logging.py` | Request correlation, stage failures, readiness logs and exclusion of query text, keys and full request URLs |
| `unit/test_data_integrity.py`, `../scripts/check_data_integrity.py` | Source manifest validation and DVC pointer metadata; independent of remote artifact availability |
| `unit/test_retrieval_adapter.py` | Catalog, embedding/document policy compatibility, chunk provenance and malformed responses |
| `unit/test_api_auth.py` | Firebase ID-token sign-in (`AUTH_MODE=firebase`) with locally signed RS256 tokens: protected routes, 401/403/503 cases, allowlist, no token or email in logs, CORS preflight |
| `unit/test_rag_auth.py` | Mocked Cloud Run ID-token authentication to a private RAG service (`RAG_AUTH`): audience, caching, refresh, 401/403 invalidation, credential failures, no token in logs |
| `unit/test_reranker.py`, additional `test_rag_api.py` cases | Active/shadow/off behavior, rule/dollar-unit priority, stable ordering, file hashes, failure fallback and bounded concurrency |
| `ml/test_reranker_export.py` | Complete immutable checkpoint export and recorded-weight validation |
| `ml/test_ere_features.py`, `ml/test_ere_selection.py` | Offline monthly/transform eligibility, lag direction, common samples, BIC block selection and finite noncausal reports |
| `ml/test_ere_history.py`, `ml/test_ere_runner.py` | Mocked FRED acquisition, snapshot integrity and immutable offline selection workflow |
| `integration/test_reranker_runtime.py` | Opt-in real CPU checkpoint parity and frozen policy evaluation; skipped in ordinary CI without local weights |
| `unit/test_fred.py`, `test_cleaning.py`, `test_chroma_store.py`, `test_rag_api.py`, `test_ingest.py` | Sentence chunks, distinct-series search, full-chunk readiness and resumable ingestion |
| `contracts/` | Pydantic contracts, decimal strings, JSON schema and fixture agreement |
| `integration/test_chunked_store.py` | Real temporary Chroma with an offline fake encoder; stale-chunk replacement and distinct-series retrieval |
| `integration/test_catalog_retrieval.py` | Opt-in live checks of all 1,000 exact IDs and distinct semantic results with chunk provenance |
| `integration/test_analysis_pipeline.py` | Historical MS2 reference pipeline + shared verifier, with external dependencies mocked |
| `e2e/test_claim_to_verdict.py` | Opt-in HTTP through the web proxy, real embeddings/Chroma and FRED |
| `apps/web/tests/*.test.mjs` | Node unit/render checks: contracts, response mapping, request deadlines/cancellation, workflow, evidence and demo behavior |
| `apps/web/tests/e2e/` | Desktop/mobile Chromium workflows and Windows/Linux visual references; intercepted API responses |
| `apps/web/tests/integration/*.spec.mjs` (Playwright specs), `tests/frontend_integration/` (isolated Compose stack and API/fixture code, not specs) | Isolated production frontend/proxy/API smoke test with synthetic external dependencies |
| `unit/test_claim_contracts.py` | Claim/analysis contract rules in `antagonist_contracts.models`: request limits, exact decimal text, explicit nulls, timezone-aware timestamps, enums, closed objects, JSON round trips and agreement with the published schemas |
| `unit/test_fred_normalization.py` | Offline FRED metadata/observation normalization edges: malformed payloads, request construction, missing values, key hygiene and note cleaning, with the HTTP layer replaced |
| `integration/test_retrieval_pipeline.py` | Catalog to chunks to real temporary Chroma to retrieval with a deterministic fake encoder: ranking by word overlap, re-indexing, reopening, revision/dimension mismatches, resumable ingest and RAG API readiness. It does not measure real embedding quality; runs in the `rag` lane |
| `smoke/test_services_start.py` | Opt-in (`ANTAGONIST_LIVE_TESTS=1`) live check of the running Compose stack: web `/healthz` and page, API liveness versus readiness, RAG readiness, optional ERE (needs `ANTAGONIST_ERE_URL`), and no configured secret values in responses. Skips without the opt-in; it is in `LIVE_ONLY` |
| `unit/test_test_lanes.py`, `unit/test_coverage_report.py`, `unit/test_post_deploy_smoke.py` | The lane guard, the coverage report renderer (missing inputs) and `scripts/post_deploy_smoke.py` against a local HTTP server; all offline |
| `unit/test_ci_workflows.py` | Runs the real CI area selector and checks branch/tag pushes, merges, manual runs, PR filters, training-environment triggers and final coverage/browser gate wiring; offline |
| `ml/test_ere_service_edges.py`, `unit/test_ere_client_edges.py` | Edges of the ERE serving app (needs `antagonist_ere`) and of the bounded ERE client that `ere/test_service.py` and `unit/test_ere_client.py` leave open |
| Discussion edge files (`unit/test_discussion_classification_validation.py`, `test_discussion_dispatch_edges.py`, `test_discussion_jobs_runtime.py`, `test_discussion_worker_routes.py`, `test_job_storage_edges.py`) | Offline classification bounds and replay validation, Cloud Tasks outbox dispatch/reconcile, stage runner and repository selection, private worker routes and job-store failure/atomicity |
| Jev and verifier edge files (`unit/test_check_construction_periods.py`, `test_compositional_verifier_edges.py`, `test_explicit_ids_literal_dates.py`, `test_grounding_compiler_branches.py`, `test_model_extraction_decoding.py`) | Branch and failure behavior of check construction, the exact compositional verifier, explicit series IDs and literal dates, the grounding compiler and Jev model-extraction decoding |
| `../services/ere/vertexpipeline/tests/` | Vertex AI pipeline step tests (lane `ere-pipeline`); the added `test_common_edges.py` and `test_validate_select_edges.py` cover step edge cases |
| `../*/pulumi/tests/`, `../apps/pulumi/tests/`, `../infra/ci/pulumi/tests/` | Pulumi mock program tests, see [Pulumi program tests](#pulumi-program-tests) |

</details>

The [prior test ledger](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/tests/README.md) retains historical totals, repairs and earlier command transcripts. For an exact release, use the workflow run associated with its commit.
