# Tests

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../docs/milestones/ms4/STATUS_MS4.md). Published application `56a0c2d`
passed all GitHub Tests jobs; cloud deployment and independent model acceptance
remain separate. The detailed component commands below remain authoritative.

## Backend coverage and Discussion infrastructure

`scripts/run_backend_coverage.py api|rag|ere` runs the corresponding existing
offline test selection with coverage in that component's locked test image. The
API lane also collects production Discussion tests under `tests/unit`,
`tests/contracts`, every `tests/integration/test_discussion_*.py` file, and
`tests/discussion` when present. Reports include JSON, XML,
readable missing-line output and a source-hash/test-result manifest. Dependencies
remain in component locks; there is no root test environment.

CI collects API/RAG/ERE reports and runs
`python scripts/combine_backend_coverage.py artifacts/backend-coverage --floor 50`.
The required denominator is executable API runtime + RAG runtime + ERE serving
lines, including files not imported by tests. Shared contracts and ML runtime are
reported separately and cannot compensate for a backend aggregate below 50%.
Only training/offline scientific modules and infrastructure are omitted; the
precise patterns are in the runner. Shared files are merged by executable-line
union with matching source hashes, never by averaging service percentages.
Missing/failed/inconsistent component receipts fail the gate. Branch information
is retained in component reports, while the required aggregate is line coverage.

`python -m unittest tests.unit.test_backend_coverage -v` exercises missing-report,
failed-test, mismatched-source/revision and denominator failure cases. `just
test-infra` runs locked Node configuration/Pulumi-resource tests with mocks. Neither
command contacts a cloud service or establishes live model quality. The
[Discussion runbook](../infra/runbooks/discussion.md) separates local durability,
hosted IAM/queue acceptance and provider/semantic acceptance.

Coverage numbers belong to the exact source manifests in each receipt. A local
intermediate measurement is not a final CI run or hosted acceptance result.

## Argument evaluator checks

The separate MS4 [discussion acceptance candidate](../golden_dataset/discussions/acceptance-v1/README.md)
has 40 frozen synthetic inputs and proposed labels. Run
`python -m unittest tests.unit.test_discussion_acceptance -v` and
`python scripts/discussion_acceptance.py validate`; the data-integrity CI job also
runs its declared-corpus overlap screen. Run the same commands in the locked API
environment with `validate --contract-check` for actual request-schema validation.
These tests check evaluator safeguards, not model behavior. Human review, factual
evidence and a future held-out model run remain outstanding.

The maintained `scripts/evaluate_arguments.py` and test-only
`tests/argument_arithmetic.py` audit graph annotations, interpreted checks,
independent arithmetic and selected routing invariants. November 19 integration
adds exact level-change arithmetic (percent, percentage points and absolute
changes), preserves unresolved arithmetic in coverage counts, and checks result
ownership and factual-gate prerequisites. They do not import personal experiments.

```powershell
python -m unittest tests.unit.test_argument_evaluation tests.unit.test_argument_evaluation_safeguards tests.unit.test_argument_arithmetic_changes -v
```

These standard-library tests need no provider credentials. They are also collected
by the existing API Docker test target and offline CI suite. The separate live
command remains `python -m scripts.evaluate_arguments --output artifacts/NEW-RUN`;
it needs the configured local stack and providers. New output directories preserve
previous results. Unsupported or non-decisive arithmetic remains unscored and
prevents full acceptance; an abstention is not automatically an arithmetic error.

See the [before/after integration record](../docs/milestones/ms4/evidence/evaluation-integration-2026-11-19/README.md).
This is selected-field regression evaluation, not full response-schema validation
or independent model accuracy. The relative-date and monitoring prototypes remain
experimental; this integration changes no live application behavior.

## Component checks

The November 19 active `last month` path has 40 focused candidate/decoder/compiler
tests in `tests/unit/test_jev_relative_month.py`, also collected by `api-tests`.
See [relative-date integration evidence](../docs/milestones/ms4/evidence/relative-month-integration-2026-11-19/README.md)
for the separate real-provider check and the preserved legacy recording boundary.

Run from the repository root. Docker Desktop must be running for container
commands; the isolated local ERE tests below do not require it. The root .env is
needed by Compose interpolation; offline test containers receive no provider keys and
mock external requests. Image builds require network access on first use.

```powershell
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm rag-tests
docker compose --profile test run --build --rm ml-tests
docker compose build web
```

The separate [reranker-only CPU training environment](../experiments/harel/semantic-grounding-2026-10/TRAINING.md)
has its own container tests:

```powershell
docker build --target tests -f experiments/harel/semantic-grounding-2026-10/Dockerfile -t antagonist-training-tests .
docker run --rm --network none antagonist-training-tests
```

These exercise frozen-data boundaries and immutable run handling without model
downloads. The separate `Reranker training environment` CI workflow runs them.
Real short training,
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

The first suite runs workflows on desktop and mobile Chromium
with Linux visual references and intercepted API responses. The second runs browser → Nginx → FastAPI integration checks for the
new argument pipeline using recorded Jev/FRED responses and controlled retrieval,
plus the historical MS2 scenario and a browser → API → ERE HTTP round trip using
an explicitly synthetic report bundle and claim inputs. Its separate Compose
project has no host ports, live volumes or credentials.
Neither suite proves live FRED availability. Inspect intentional screenshot changes
in the pinned browser image before updating references.

The [CI workflow](../.github/workflows/test.yml) defines `data-integrity`, `offline`,
`ere-offline`, `frontend-browser`, `frontend-integration` and `frontend-security`.
The data-integrity job
tests the data validator and checks committed source hashes and DVC pointer metadata
without cloud credentials. It does not establish that remote DVC objects are retrievable.
The last job audits npm dependencies and scans the shipped frontend image for
high/critical vulnerabilities; the image scan still runs if the npm audit fails,
unless the workflow is canceled. The temporary
build-only advisory exception and image-update procedure are in the
[frontend maintenance guide](../apps/web/README.md#dependency-and-image-maintenance).
Release counts and validation scope are recorded in the
[October 17 update](../docs/milestones/ms2/frontend-integration-2026-10-17.md).
The [active reranker validation](../docs/milestones/ms2/reranker-active.md) records
the October 18 baseline/after counts, classifier retirement, checkpoint tests,
279 real HTTP ranking checks and unchanged live factual results. Earlier
[shadow validation](../docs/milestones/ms2/reranker-shadow.md) remains history.
The [November 4 coverage review](../docs/engineering/test-coverage-review-2026-11-04.md)
records that dated rerun, fixed defects and remaining coverage limits.

## November 12 CI repair

The main-branch run `43157085020` failed only `data-integrity` and
`frontend-security`; its other four jobs passed. The registry omitted four
already committed November 11 cloud-evidence JSON files. An intentional
`scripts/check_data_integrity.py --refresh` registered those records without
changing existing hashes, frozen labels or evidence. The shipped image needed
patched `libxslt`, `musl`/`musl-utils` and `zlib`; see
[image maintenance](../apps/web/README.md#dependency-and-image-maintenance).
Neither gate was disabled or given a new exception.

Local validation of the repair, separate from a new GitHub run:

| Check | Result |
|---|---|
| `python -m unittest discover -s tests/unit -p test_data_integrity.py` | 10 passed |
| `python scripts/check_data_integrity.py` | 174 versioned files passed |
| `docker build --target runtime -f apps/web/Dockerfile -t antagonist-ci-web .` | Passed contract drift, formatting, lint, typecheck, 108 frontend tests and production build |
| Pinned Playwright browser image, `npm run test:browser` | 20 passed, including visual comparisons |
| Isolated Compose browser → Nginx → API → ERE, `npm run test:integration` | 6 passed; isolated stack removed afterward |
| Build-stage `npm run audit:check` | Passed; five moderate/low advisories, zero unexcepted high/critical |
| CI-pinned Trivy scan of the patched shipped image | Zero high/critical findings; runtime user remains UID 101 |

These are offline/controlled-dependency checks, not new model-quality,
live-provider or cloud deployment evidence.

## Authentication, logging and cloud evidence

`tests/unit/test_api_auth.py` exercises `AUTH_MODE=firebase` with locally signed
RS256 tokens and mocked public-key lookup: protected ready/examples/analyze
routes, public liveness, provider/verified-email allowlist checks, sanitized
401/403/503 outcomes and CORS. `AUTH_ENABLED` is not a runtime setting.
`tests/unit/test_rag_auth.py` and `tests/unit/test_ere_client.py` mock
metadata-server service-identity tokens, expiry/refresh, rejection and forwarding
of `X-Request-ID`. These are not live IAM or Firebase provider checks.
`apps/web/tests/auth-session.test.mjs` covers runtime configuration and the
browser API session/token behavior; it does not perform real Google sign-in.

API/RAG request and stage logging tests, plus the ERE service suite, check JSON
severity, correlation and secret/text exclusion. The
[November 11 cloud record](../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
separately records signed-in Hosting readiness, authenticated FRED-backed
analysis, API/RAG Cloud Logging correlation and a successful ERE bundle pipeline.
Its RAG revision had `RERANKER_MODE=off`; this is not trained-reranker cloud
inference or held-out ERE evaluation. The standalone
[Vertex pipeline tests](../services/ere/vertexpipeline/README.md) use their own
locked environment and mocked cloud/runner boundaries, outside the default
application Docker suites.

## Offline ERE checks

The standalone [ERE report service](../services/ere/README.md) has additional
tests in `tests/ere/`, artifact validation in `tests/ml/test_ere_artifacts.py`,
standalone schemas in `tests/contracts/test_ere_contracts.py` and client failure/
deadline checks (including mocked Cloud Run ID-token
authentication and `X-Request-ID` forwarding) in `tests/unit/test_ere_client.py`.
`tests/ere/test_service.py` also checks the service's JSON log events, request-ID
correlation and exclusion of bodies, credentials and artifact paths. The `ere-offline` CI job also
builds `services/ere/Dockerfile --target tests` and runs it without network access.
This lightweight service image does not install the scientific extra. Real HTTP
and Docker evidence is recorded in the [stage 2 report](../docs/milestones/ms3/evidence/ere-stage2-2026-11-06/README.md).

The stage 1 ERE tests use synthetic history and mocked provider responses. They
exercise complete monthly calendars, guarded transformations, common-sample BIC
selection, whole predictor blocks, acquisition/vintage validation, snapshot hashes
and immutable report replay. They do not evaluate forecasting accuracy or causal
truth. Application attachment is covered separately by
`tests/contracts/test_ere_application.py`, `tests/unit/test_ere_adapter.py` and
`tests/integration/test_argument_ere.py`, plus frontend guards and browser tests.
These exercise exact metric mapping, gate blocking, request reuse, shared budgets,
malformed responses and preservation of facts when ERE fails.

Run in the separate locked scientific environment, from the repository root:

```powershell
uv run --link-mode copy --project ml --extra ere --locked --isolated python -m pytest -q tests/ml/test_ere_features.py tests/ml/test_ere_selection.py tests/ml/test_ere_history.py tests/ml/test_ere_runner.py
docker build --target ere-tests -f ml/Dockerfile -t antagonist-ere-tests .
docker run --rm --network none antagonist-ere-tests
```

The new `ere-offline` CI job builds that target and runs it without network access.
The default ML/exporter test image excludes the ERE test files, preserving its
lightweight dependencies. The [stage 1 evidence](../docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md)
records the initial Windows execution and Docker-engine blocker. The subsequent
[stage 2 record](../docs/milestones/ms3/evidence/ere-stage2-2026-11-06/README.md)
records completed local container checks after Docker recovered. Added CI configuration is
not evidence of a successful GitHub run. Live snapshot acquisition is an explicit
[runner command](../ml/README.md#offline-ere-pilot), never a default test action.

## Test map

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
| `apps/web/tests/integration/`, `tests/frontend_integration/` | Isolated production frontend/proxy/API smoke test with synthetic external dependencies |

Live checks require the running stack and valid server-side Jev/FRED keys:

```powershell
docker compose up --build -d
python scripts/smoke_test.py
$env:ANTAGONIST_LIVE_TESTS = '1'
uv run --project services/api --locked python -m pytest -q tests/e2e tests/integration/test_catalog_retrieval.py
Remove-Item Env:ANTAGONIST_LIVE_TESTS
```

These helpers and `ANTAGONIST_BASE_URL` do not supply user/service authorization
headers. Use an unauthenticated local stack; substituting the hosted URL does
not make them Firebase/Cloud Run acceptance checks.

For the complete frozen golden raw-text evaluation, use
`uv run --project services/api --locked python -m scripts.evaluate_golden --reference-date 2026-10-18 --output artifacts\golden-evaluation.json`.
It requires active RAG and full live API readiness and never rewrites the dataset.
It sends no Firebase token and cannot run unchanged against the November 11
authenticated cloud stack with reranking off.
See [the golden dataset guide](../golden_dataset/README.md#evaluate-the-live-application-without-changing-labels)
for mapping, denominators and limitations. Its scoring regression tests can run
without Docker or FRED:

```powershell
uv run --project services/api --locked python -m pytest -q tests/unit/test_golden_evaluation.py
```

The live test checks current values against their arithmetic, not a hard-coded
historical value. FRED can revise observations. To explicitly save a recorded run:

```powershell
python scripts/smoke_test.py --output artifacts/new-live-argument-http.json
```

Offline fixtures are synthetic unless explicitly identified as the recorded live
run. They never serve real API requests. These files are comment-only scaffolds
and collect no tests: `integration/test_retrieval_pipeline.py`,
`smoke/test_services_start.py`, `unit/test_claim_contracts.py` and
`unit/test_fred_normalization.py`. File counts are not passing-test evidence.

The [MS3 plan](../docs/milestones/ms3/PLAN_ms3_v2.md) defines remaining ERE and
generated-explanation checks. Argument coverage is documented below. The offline
ERE foundation now has its optional scientific environment and CI target; future
held-out evaluation, calibrated forecasts and generated explanation are not
established by those tests. Serving/application tests and live evidence are
recorded in [stage 3](../docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md). Record cloud
evidence separately from offline checks.

The 3,000 generated catalog cases establish reviewed template behavior, not broad
natural-language understanding. Golden cases reuse development material. Ordinary
CI also does not load a real reranker checkpoint, exercise real FRED availability,
prove remote DVC recovery or validate a cloud deployment. Keep those evidence
boundaries visible when reporting passing tests.

`fixtures/reranker_parity.json` is a recorded experiment fixture: real FRED
metadata paired with frozen model outputs. It is an inference parity check, not
an independent quality benchmark. `scripts/smoke_reranker.py` separately compares
real HTTP retrieval results before/after shadow activation and exercises concurrent calls.
See the [reranker validation and commands](../docs/milestones/ms2/reranker-shadow.md).

`scripts/smoke_reranker_active.py` checks active HTTP retrieval order against saved checkpoint predictions, candidate preservation and concurrency. Full Jev/FRED analysis is checked by `smoke_test.py` and `smoke_arguments.py`; historical combined scripts are in `scripts/archive/ms2/`. Its inputs and limitations are in the active validation report.

## Jev argument integration (November 4)

Production no longer imports the regex grounder. Existing MS2 grounding and
174-sentence golden checks run against explicit `tests/reference/` copies to
preserve their historical comparison meaning; these counts are not Jev accuracy.
The old browser scenario is also a reference regression. New production coverage:

| Tests | Coverage |
| --- | --- |
| `unit/test_jev_client.py` | Real wire shape, pinned model, malformed choices/probabilities, size/time/call/concurrency limits, provider errors and secret-safe logs |
| `unit/test_argument_gate.py` | Supported facts versus failed/unknown prerequisites, OR/conditional/negative structures, incomplete extraction and unrelated failures |
| `contracts/test_argument_contract.py` | Statement/result/link ownership, exact source spans, zero results, orphan records and false passing gates |
| `integration/test_argument_pipeline.py` | Fourteen recorded actual Jev arguments through production prompts/context/compiler/FRED/verifier, API routing, cancellation and partial/total dependency failures |
| `unit/test_argument_live_evidence.py` | Independent rational arithmetic for nine live results, including amount and full annual mean |
| `../apps/web/tests/argument.test.mjs` | Real response guards, zero/one/multiple statements, selected evidence rendering and no invented relationship verdicts |
| `../apps/web/tests/integration/argument.spec.mjs` | Browser → Nginx → actual argument pipeline with recorded external calls; selection, edits, relationship gates and narrow-screen layout |

The API Docker test target includes the new argument integration suite. Frontend
checks include the new guard/render tests; the existing frontend-integration CI
job runs the new browser scenarios. No Jev/FRED secret is needed by default CI.
Recordings are under `tests/fixtures/jev`; see their provenance README. Real live
provider evidence is separate from these replays.

```powershell
uv run --project services/api --locked python -m pytest -q tests/unit/test_jev_client.py tests/unit/test_argument_gate.py tests/contracts/test_argument_contract.py tests/integration/test_argument_pipeline.py tests/unit/test_argument_live_evidence.py
uv run --env-file .env --project services/api --locked python scripts/smoke_arguments.py --output artifacts/new-argument-smoke
python scripts/smoke_test.py --output artifacts/new-argument-http-smoke.json
```
