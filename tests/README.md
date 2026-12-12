# Tests

**Offline reviewer boot:** `just up` / `just up` now default to bundled
examples without provider keys. Startup runs real HTTP/worker/persistence smoke
checks. CI's `frontend-integration` job also boots this stack and runs desktop/mobile
example/history checks with `OFFLINE_DEMO=1`. These checks use cached receipts;
`tests/e2e` live-provider checks remain separate, opt-in and are not model-quality
proof. See [scope/provenance](../demo/offline/README.md).

**December 12 MS5:** backend line coverage is enforced at **70%**; browser/proxy/API
integration runs on every PR. The separate Vertex reranker training and publication
suite runs as `reranker-pipeline` in an offline, locked CPU image (72 tests at the
initial local check). Ten Pulumi programs have mock tests. See the
[release runbook](../infra/runbooks/ms5-release-automation.md) for cloud verification.
These offline checks do not prove live model quality or deployment success.

**December 1 released baseline:** [release evidence](../docs/milestones/ms4/evidence/release-2026-12-01/README.md)
records the full local suites and exact-main CI, with 93.02% API/backend line
coverage. Bounded real-provider/cloud runs are separate from offline CI and
independent semantic acceptance. The submission profile adds
`just check-live-compose` (or `python scripts/check_live_compose.py` with Docker
Compose installed): a credential-free rendered-configuration check in the
`offline` CI job. It checks full service selection, matching worker settings,
read-only worker ADC mounts, shadow ranking and loopback ports.

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../docs/milestones/ms4/documents/STATUS_MS4.md). Published application `56a0c2d`
passed all GitHub Tests jobs; cloud deployment and independent model acceptance
remain separate. The detailed component commands below remain authoritative.

## Testing strategy

Tests are layered, and the default is offline and deterministic. Unit and
integration tests run in locked Docker images with the network disabled, so a pass
does not depend on Jev, FRED, Vertex AI or Hugging Face being reachable. External
providers are replaced by recorded responses, fakes or mocks. System tests drive the
built frontend in a real browser. Tests that need the running stack or real providers
are opt-in and no CI job runs them, so a CI pass is evidence about code paths, not
about live model quality or provider availability.

| Level | What it checks | Where | Tool | CI job | Run locally |
|---|---|---|---|---|---|
| Unit (backend) | One function or module at a time: grounding, calculations, the verifier, contracts, API and RAG routes with dependencies replaced, logging, authentication, reranker export and ERE selection | `tests/unit/`, `tests/contracts/`, `tests/ml/` | pytest | `offline`, `ere-offline` | `just test-api`, `just test-rag`, `just test-ml`, `just test-ml-ere` |
| Unit (frontend) | Response mapping, request deadlines and cancellation, workflow state and rendered components | `apps/web/tests/*.test.mjs` | Node's built-in test runner | `frontend-coverage` | `npm test` in `apps/web` |
| Unit (infrastructure) | Each Pulumi program's configuration and resource graph, without cloud credentials | `tests/` in each Pulumi directory | Node's built-in test runner with Pulumi mocks | `infrastructure` | `just test-infra` |
| Integration | Several components together: the argument and Discussion pipelines through the API with recorded providers, retrieval over a real temporary Chroma store with a fake encoder, and the ERE service with its client | `tests/integration/`, `tests/ere/`, `golden_dataset/test_application.py` | pytest | `offline`, `ere-offline` | `just test-api`, `just test-rag`, `just test-ere` |
| System | User flows in a browser. One suite runs the workflows on desktop and mobile Chromium with visual references and intercepted API responses. The other runs browser → Nginx → FastAPI → ERE in an isolated Compose stack with recorded Jev/FRED responses | `apps/web/tests/e2e/`, `apps/web/tests/integration/`, `tests/frontend_integration/` | Playwright | `frontend-browser`, `frontend-integration` | [Frontend workflow and production-path checks](#frontend-workflow-and-production-path-checks) |
| Live (opt-in) | The running stack with real Jev, RAG and FRED | `tests/e2e/`, `tests/smoke/`, `tests/integration/test_catalog_retrieval.py` | pytest with `ANTAGONIST_LIVE_TESTS=1` | None | [tests/e2e](e2e/README.md), [tests/smoke](smoke/README.md) |

The same workflow runs checks that are not test levels: `lint` (Ruff and the
test-lane check), the frontend contract, format, lint and type checks in
`frontend-coverage`, `data-integrity` (data manifest and DVC pointers),
`frontend-security` (dependency audit and an image scan of the shipped Nginx image)
and the runtime-image audits in `offline` and `ere-offline`.

**Tools.** pytest runs every Python test through
[scripts/test_lanes.py](../scripts/test_lanes.py), and coverage.py measures backend
coverage. Ruff 0.17.6 lints Python. The frontend uses Node 22's built-in test runner
and coverage, oxlint, oxfmt and the TypeScript compiler; Playwright 1.64.1 runs the
browser suites in a pinned image. Pulumi programs use Node's test runner with Pulumi
mocks. Docker and Compose provide the locked test images, and Trivy scans the web image.

**Coverage.** CI measures line coverage of the API, RAG and ERE serving code and
fails the `backend-coverage` job below 70%. `coverage-report` posts one table for
backend, frontend and Pulumi coverage on each pull request. On November 25, 2026 the
report on pull request #23 (commit `cc1017c`) showed 95.1% backend line coverage
(3,255 of 3,421 lines): API 94.8%, RAG 96.3% and ERE 97.8%, with the frontend at
88.1% and the Pulumi programs at 99.1%. Coverage is code exercised, not model
accuracy. See [Backend coverage](#backend-coverage-and-discussion-infrastructure).

**Run the tests yourself.** The offline lanes need Docker with Compose and `just` or
`make`; there is no root Python environment. `check-all` also needs `uv` (Ruff and
the lane check) and Node 22 (Pulumi tests), and `coverage` needs `uv`.

```powershell
just check-all          # or: make check-all. Ruff, lane check, every offline Docker lane, the frontend gate, Pulumi tests
just test-api           # one lane; also test-rag, test-ml, test-ml-ere, test-ere, test-ere-pipeline
just coverage           # backend coverage for the API, RAG and ERE, with the 70% floor
make test-web-browser   # browser workflow and visual checks in the pinned Playwright image
```

For the frontend alone, run `npm ci` and `npm run check` in `apps/web`. The sections
below give each lane's files, the browser and integration commands and the coverage
rules; the [test map](#test-map) says what each test file checks.
[CONTRIBUTING.md](../CONTRIBUTING.md#validation-before-publication) says when the CI
workflow runs and which jobs a change triggers.

## Lint, test lanes and local gates

Merged to `main` in pull request #18. Pull request #22's
[Tests run](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45440714060)
on November 24, 2026 ran every Tests job and all of them passed.

**Python lint.** The root [ruff.toml](../ruff.toml) is the only Python lint
configuration. CI, `justfile` and `Makefile` pin Ruff 0.17.6 and run check mode only:
`ruff format` is not enforced, so existing formatting stays.

```powershell
uvx ruff@0.17.6 check .
just lint        # or: make lint
```

- Rules: `E4`, `E7`, `E9`, `F`, `B`, `I` and `UP` for Python 3.12. `B905` is ignored
  because `zip(strict=...)` would change behavior on unequal lengths. First-party
  import roots are listed under `[lint.isort]`.
- Excluded: `experiments`, `docs`, `artifacts`, virtualenvs and
  `node_modules`.
- `E402` is ignored for `scripts/*.py`, `golden_dataset/test_application.py`, the
  `explore_fred_metadata.ipynb` notebook and `tests/frontend_integration/api.py`,
  which set up `sys.path` or fixtures before importing project code.
- `packages/contracts/src/antagonist_contracts/__init__.py` has a `# isort: split`
  marker before the Discussion imports. They must follow `.models` because
  `discussion` imports it and `models` re-imports `discussion`; sorting across the
  marker would create a circular import.
- `tests/ere/conftest.py` re-exports the `synthetic_bundle` fixture from
  `tests/ml/test_ere_artifacts.py` so pytest resolves it by name in the ERE service
  tests. Importing it into the test module would shadow it with the test parameter
  (Ruff F811), hence the `noqa` there.

The `lint` job in the [CI workflow](../.github/workflows/test.yml) runs
`ruff check --output-format=github .` and then `python scripts/test_lanes.py check`.
Frontend lint and formatting remain part of `npm run check` in `apps/web`.

**Test lanes.** [scripts/test_lanes.py](../scripts/test_lanes.py) is the single
source of which test files run in which offline Docker test image. Each Docker test
stage's default command (`python scripts/test_lanes.py run <lane>`) and
`scripts/run_backend_coverage.py` read it, so a hand-maintained list can no longer
leave a file out of one copy.

| Lane | Image and target | Compose service, just recipe | Collects |
|---|---|---|---|
| `api` (default) | `services/api/Dockerfile` `tests` | `api-tests`, `test-api` | Every `tests/unit`, `tests/contracts` and `tests/discussion` file not claimed below, the API/argument/Discussion integration files, `golden_dataset/test_application.py` |
| `rag` | `services/rag_api/Dockerfile` `tests` | `rag-tests`, `test-rag` | Listed FRED, cleaning, Chroma, RAG API, reranker, ingest and RAG logging unit tests plus the Chroma, reranker-runtime and retrieval-pipeline integration files |
| `ml` (default) | `ml/Dockerfile` `tests` | `ml-tests`, `test-ml` | Every `tests/ml` file not claimed by `ml-ere` or `ere` |
| `ml-ere` | `ml/Dockerfile` `ere-tests` | `ml-ere-tests`, `test-ml-ere` | ERE features, selection, history and runner tests (needs the `ere` extra) |
| `ere` | `services/ere/Dockerfile` `tests` | `ere-tests`, `test-ere` | `tests/ere/test_*.py`, ERE artifact validation and ERE contract tests |
| `ere-pipeline` | `ml/Dockerfile` `ere-pipeline-tests` | `ere-pipeline-tests`, `test-ere-pipeline` | The whole `services/ere/vertexpipeline/tests` directory |

Specific lanes (`rag`, `ere`, `ml-ere`, `ere-pipeline`) and the `LIVE_ONLY` and
`NOT_RUN` lists claim files first; the default lanes `api` and `ml` take the rest.
`LIVE_ONLY` holds `tests/e2e/test_*.py`, `tests/smoke/test_*.py` and
`tests/integration/test_catalog_retrieval.py`, which need the running stack or real
providers and are collected by no offline lane. `NOT_RUN` is empty and requires a
reason for each entry. The script's own lists are authoritative for exact files.

```powershell
python scripts/test_lanes.py list api        # print a lane's pytest paths
python scripts/test_lanes.py run api         # run it with pytest (extra args after --)
python scripts/test_lanes.py check           # every test file has exactly one home
```

The script is standard library only. A new file under `tests/unit`, `tests/contracts`
or `tests/discussion` joins `api` automatically, and a new `tests/ml` file joins `ml`.
A new file anywhere else, for example `tests/integration`, has no default and
`check` fails until you add it to a lane, `LIVE_ONLY` or `NOT_RUN`. A file claimed
by two lanes or a listed file that does not exist also fails the check.
`tests/unit/test_test_lanes.py` runs the same check in the `api` lane and covers the
default, unassigned, missing and doubly-assigned cases against temporary trees.

`pytest.ini` sets `addopts = -rs`, so skip reasons are printed. Real-weight and live
files report why they skipped instead of passing silently, for example
`test_reranker_runtime.py` without local weights.

**Recipes.** The [justfile](../justfile) and [Makefile](../Makefile) share these targets:

| Target | Runs |
|---|---|
| `lint` | Ruff check as above |
| `test-lanes` | `scripts/test_lanes.py check` |
| `test` | The `api`, `rag`, `ml`, `ml-ere`, `ere` and `ere-pipeline` lanes in Docker, then `docker compose build web` (frontend checks) |
| `test-infra` | `npm ci` and `npm run --if-present test` in all ten Pulumi projects |
| `check-all` | `lint`, `test-lanes`, `test` and `test-infra`: the offline Python, frontend build and Pulumi checks CI runs. It does not run the browser suites, coverage floor, data-integrity or image-scan jobs |

Only the `justfile` has one recipe per lane: `test-api`, `test-rag`, `test-ml`,
`test-ml-ere`, `test-ere` and `test-ere-pipeline`. Without `just`, run a single lane
with `docker compose --profile test run --build --rm <service>` using the service
names in the lane table. Every Compose test service (`api-tests`, `rag-tests`,
`ml-tests`, `ml-ere-tests`, `ere-tests`, `ere-pipeline-tests`) sets
`network_mode: none`, matching CI's `docker run --network none`, so a test that
reaches the network fails locally instead of only in CI.

## Backend coverage and Discussion infrastructure

`scripts/run_backend_coverage.py api|rag|ere` runs the same files as that
component's lane in its locked test image (it calls `lane_paths` from
`scripts/test_lanes.py`) with coverage. The `api` lane includes the production
Discussion tests under `tests/unit`, `tests/contracts`,
`tests/integration/test_discussion_*.py` and `tests/discussion` when present.
`tests/unit/test_ere_client.py` is a `tests/unit` file and so now runs in `api`, no
longer in the `ere` run. Reports include JSON, XML,
readable missing-line output and a source-hash/test-result manifest. Dependencies
remain in component locks; there is no root test environment.

CI collects API/RAG/ERE reports and runs
`python scripts/combine_backend_coverage.py artifacts/backend-coverage --floor 70`.
The required denominator is executable API runtime + RAG runtime + ERE serving
lines, including files not imported by tests. Shared contracts and ML runtime are
reported separately and cannot compensate for a backend aggregate below 70%.
Only training/offline scientific modules and infrastructure are omitted; the
precise patterns are in the runner. Shared files are merged by executable-line
union with matching source hashes, never by averaging service percentages.
Missing/failed/inconsistent component receipts fail the gate. Branch information
is retained in component reports, while the required aggregate is line coverage.

`python -m unittest tests.unit.test_backend_coverage -v` exercises missing-report,
failed-test, mismatched-source/revision and denominator failure cases. It does not
contact a cloud service or establish live model quality. The
[Discussion runbook](../infra/runbooks/discussion.md) separates local durability,
hosted IAM/queue acceptance and provider/semantic acceptance.

Coverage numbers belong to the exact source manifests in each receipt. A local
intermediate measurement is not a final CI run or hosted acceptance result.

### Coverage report on pull requests

The `coverage-report` job in [test.yml](../.github/workflows/test.yml) runs after
`backend-coverage`, `infrastructure` and `frontend-coverage` (with `always()`, so a
failed input still produces a report) and runs
[scripts/coverage_report.py](../scripts/coverage_report.py). It reads the three
inputs below and renders markdown to the job summary. On pull requests from the same
repository it also creates or updates one sticky comment, identified by the hidden
marker `<!-- antagonist-coverage-report -->`; fork pull requests get the job summary
only, and the comment step cannot fail the job.

| Input | Source | Enforcement |
|---|---|---|
| Backend (API, RAG, ERE) | `backend-coverage-*` artifacts and `summary.json` from `combine_backend_coverage.py` | Line floor of 70% stays enforced in `backend-coverage`, not here |
| Frontend | `npm run test:coverage` in `apps/web` (Node built-in coverage, `lcov.info`), uploaded by the `frontend-coverage` job, which also runs the contract, format, lint and type checks | None; informational |
| Pulumi programs | `pulumi-coverage-<slug>` artifacts, one `lcov.info` per `infrastructure` matrix leg, produced by `node --experimental-test-coverage` over `tests/*.test.js` (skipped for a directory without such files) | None; the step is `continue-on-error` |

The report has shields.io badges, a table with a text progress bar, covered/total
lines, branches and floor status per component (backend total, API, RAG, ERE,
frontend, Pulumi total and each Pulumi program), and a collapsed table of the ten
lowest-covered backend files. A missing component renders as `n/a` and never fails
the build. The report is informational: it is not a second gate and does not change
the backend denominator described above. `tests/unit/test_coverage_report.py` covers
rendering and missing inputs.

### Pulumi program tests

Every Pulumi project has `npm test` using Pulumi mocks and no cloud credentials.

| Project directory | `infrastructure` matrix slug |
|---|---|
| `services/api/pulumi` | `api` |
| `services/rag_api/pulumi` | `rag-api` |
| `services/data/pulumi` | `data` |
| `services/auth/pulumi` | `auth` |
| `services/ere/pulumi` | `ere` |
| `apps/pulumi` (web hosting) | `apps` |
| `infra/ci/pulumi` | `infra-ci` |
| `infra/gke/pulumi` | `gke` |
| `infra/gke-apps/pulumi` | `gke-apps` |
| `experiments/pam/reranker-vertex-ai/pulumi` | `reranker` |

The CI `infrastructure` job is a matrix over these ten directories, so its checks
appear as `infrastructure (<dir>)`, for example `infrastructure (apps/pulumi)`. Locally,
`just test-infra` or `make test-infra` runs `npm ci --ignore-scripts` and
`npm run --if-present test` in each. The reusable
[_pulumi-up.yml](../.github/workflows/_pulumi-up.yml) also runs
`npm run --if-present test` before every `pulumi up` in the deploy workflows. These
tests check configuration and the resource graph, not deployed behavior.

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
needed by Compose interpolation; offline test containers receive no provider keys,
run with no network (`network_mode: none`) and mock external requests. Image builds
require network access on first use. The lanes and their files are described in
[Lint, test lanes and local gates](#lint-test-lanes-and-local-gates).

```powershell
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm rag-tests
docker compose --profile test run --build --rm ml-tests
docker compose --profile test run --build --rm ml-ere-tests
docker compose --profile test run --build --rm ere-tests
docker compose --profile test run --build --rm ere-pipeline-tests
docker compose build web
```

`just test` and `make test` run exactly this list.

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

A local build of the web image (`docker compose build web`) runs contract drift,
formatting, lint, TypeScript, Node's built-in unit/render tests and the static
production build before producing its Nginx runtime. Use Node 22 with `npm ci` and
`npm run check` inside `apps/web`. In CI the image build argument `WEB_GATE=build`
skips that gate and runs only the production build: the `frontend-coverage` job runs
contract drift, formatting, lint, TypeScript and the unit tests (with coverage)
natively, once per Tests run, instead of once in each Docker job. The isolated
integration Compose project reads `WEB_GATE` from the environment and defaults to the
full gate.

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

The [CI workflow](../.github/workflows/test.yml) defines `lint`, `data-integrity`,
`offline`, `ere-offline`, `backend-coverage`, `infrastructure` (a matrix, see
[Pulumi program tests](#pulumi-program-tests)), `frontend-coverage`, `frontend-browser`,
`frontend-integration`, `frontend-security` and `coverage-report`, plus the `changes`
`reranker-pipeline` and `tests-passed` jobs. Every PR runs `frontend-integration`,
including Markdown-only PRs. Other PR jobs run when
files it builds or tests changed (backend, data, frontend, lint or a Pulumi
directory), and the coverage comment marks unchanged areas as skipped. Manual runs
and edits to shared wiring run everything. Every branch/tag push also runs every
area, including branches without PRs and the final `main` commit after a merge.
There is no merged-PR lookup or test skip on pushes. A push on an open PR branch
therefore gets a full push run and the filtered PR run. Release workflow changes
also select all areas. Pushes select every job. `tests-passed` is the
single check to require in branch protection. See
[CONTRIBUTING.md](../CONTRIBUTING.md#validation-before-publication).

The November 26 follow-up is checked locally by
`tests/unit/test_ci_workflows.py`. It executes the workflow's actual Python area
selector for branch pushes, direct/merge pushes, tag pushes, manual runs and PR
filters; it also guards the unrestricted push triggers and coverage/browser gate
wiring. The API test image copies workflow definitions only in its test
stage. Run `uv run --project services/api --locked python -m pytest -q tests/unit/test_ci_workflows.py`
from the repository root. These regression checks do not submit GitHub jobs or
establish branch protection. Historical CI/coverage receipts keep their original
commits and trigger behavior.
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

Current note: this table is the November 12 record and is not rerun. The Playwright
integration suite in `apps/web/tests/integration` now has seven tests in four spec files
(`argument`, `discussion`, `ere` and `production`), so "6 passed" is that date's
count, not the current one.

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
locked environment and mocked cloud/runner boundaries. They are the `ere-pipeline`
lane: the `ere-pipeline-tests` stage of `ml/Dockerfile`, run by the `ere-offline` CI
job and by `just test`, separate from the API/RAG/ML application suites.

## Post-deploy smoke checks

[scripts/post_deploy_smoke.py](../scripts/post_deploy_smoke.py) checks the deployed
dev services after a Pulumi deploy. It uses only the standard library, never calls
`gcloud`, and takes ID tokens only from `RAG_ID_TOKEN` and `ERE_ID_TOKEN`, which it
redacts from every line it prints.

```powershell
python scripts/post_deploy_smoke.py --check web,api,rag,ere --web-url URL --api-url URL --rag-url URL --ere-url URL
```

URLs fall back to `WEB_URL`, `API_URL`, `RAG_URL` and `ERE_URL`; `--timeout` (or
`SMOKE_TIMEOUT`, default 300 seconds) bounds each sub-check including retries.
Transient results (no response, 429 or 5xx) are retried with exponential backoff
from 2 to 20 seconds. Each line is `PASS`, `FAIL` or `SKIP`; the exit code is 1 if
any check failed.

| Check | What it asserts |
|---|---|
| `web` | `GET /` serves HTML; `GET /app-config.json` is JSON whose `apiBaseUrl` equals the API URL and whose `firebase.projectId` and `firebase.authDomain` are non-empty. Needs both web and API URLs |
| `api` | `GET /api/v1/health` is 200; `GET /api/v1/examples` is 401 with no token and with an invalid token; a CORS preflight from the web origin allows that origin and the `authorization` header (skipped without a web URL) |
| `rag` | `GET /ready` is 200 with a Cloud Run ID token and 401/403 without one |
| `ere` | `GET /api/v1/health` is 200 with an ID token and 401/403 without one; reported `SKIP` when no ERE URL exists (the stack output is absent until an ERE bundle is promoted) |

In CI, the reusable [_post-deploy-smoke.yml](../.github/workflows/_post-deploy-smoke.yml)
reads the stack URLs from Pulumi outputs and, for `rag` and `ere`, obtains an ID token
for the deploy service account through workload identity federation. Each
`deploy-*.yml` workflow ends with a `smoke` job that runs after its stacks apply:

| Workflow | Checks |
|---|---|
| `deploy-api.yml` | `api,web` |
| `deploy-auth.yml` | `api` |
| `deploy-data.yml`, `deploy-rag.yml` | `rag` |
| `deploy-ere.yml` | `ere` |
| `deploy-web.yml` | `web,api` |

The manual [post-deploy-smoke.yml](../.github/workflows/post-deploy-smoke.yml)
(`workflow_dispatch` only, no schedule) runs all four checks. Per the workflow comments,
the ID-token checks can obtain credentials only from `refs/heads/main`; from another
ref, only `web` and `api` can run.

Authenticated API calls are deliberately not covered: CI cannot obtain a Firebase ID
token for an allowlisted Google user, so these checks prove deployment, routing, the
401 auth gate and CORS, not signed-in analysis. They are not evidence of model or
application correctness. `tests/unit/test_post_deploy_smoke.py` tests the script
offline against a local HTTP server. Record actual deployed-run results separately;
this documentation is not one.

## Offline ERE checks

The standalone [ERE report service](../services/ere/README.md) has additional
tests in `tests/ere/`, artifact validation in `tests/ml/test_ere_artifacts.py`,
standalone schemas in `tests/contracts/test_ere_contracts.py` and client failure/
deadline checks (including mocked Cloud Run ID-token
authentication and `X-Request-ID` forwarding) in `tests/unit/test_ere_client.py`.
`tests/ere/test_service.py` also checks the service's JSON log events, request-ID
correlation and exclusion of bodies, credentials and artifact paths. The `ere-offline` CI job also
builds `services/ere/Dockerfile --target tests` and runs it without network access,
and builds and runs the `ere-pipeline-tests` stage of `ml/Dockerfile` the same way.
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

Live checks require the running stack and valid server-side Jev/FRED keys:

```powershell
docker compose up --build -d
python scripts/smoke_test.py
$env:ANTAGONIST_LIVE_TESTS = '1'
uv run --project services/api --locked python -m pytest -q tests/e2e tests/smoke tests/integration/test_catalog_retrieval.py
Remove-Item Env:ANTAGONIST_LIVE_TESTS
```

`tests/smoke` separates liveness from readiness: `/api/v1/ready` runs a small live
Jev/RAG/FRED analysis, so the stack needs the same keys. Its default addresses are the Compose host ports and can
be overridden with `ANTAGONIST_BASE_URL`, `ANTAGONIST_API_URL` and
`ANTAGONIST_RAG_URL`. The ERE test runs only when `ANTAGONIST_ERE_URL` is set.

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
run. They never serve real API requests. `integration/test_retrieval_pipeline.py`,
`smoke/test_services_start.py`, `unit/test_claim_contracts.py` and
`unit/test_fred_normalization.py` were comment-only scaffolds in earlier revisions
and are now executable tests (see the test map). Only the smoke file is live-only.
File counts are not passing-test evidence, and none of these has been recorded here
as a CI run.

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

`scripts/smoke_reranker_active.py` checks active HTTP retrieval order against saved checkpoint predictions, candidate preservation and concurrency. Full Jev/FRED analysis is checked by `smoke_test.py` and `smoke_arguments.py`; historical combined scripts are linked from [the archive](../archive/README.md). Its inputs and limitations are in the active validation report.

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
