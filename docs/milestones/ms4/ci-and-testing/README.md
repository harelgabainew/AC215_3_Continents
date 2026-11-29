# MS4 CI and testing

**Status:** MS4 CI follow-up, written locally on November 26, 2026 on `386df98`,
rebased on `main` at `0a836d1` and published as pull request #30 on November 28.
The follow-up expands automatic push checks. Its first GitHub runs are listed
under "Follow-up execution evidence" in section 3.
Recorded CI/coverage evidence below remains pinned to `6cbe4cf`.
MS4 record for deliverables 3, 4 and 5. The authorities are
[test.yml](../../../../.github/workflows/test.yml),
[scripts/test_lanes.py](../../../../scripts/test_lanes.py) and the
[test guide](../../../../tests/README.md); where this page differs, they are right.

**Evidence:** [run 45805523194](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45805523194),
a manual `Tests` run on `6cbe4cf` after pull requests #26 and #25 merged. 19 of 19
jobs passed. Coverage from that run: [coverage-2026-11-26.md](coverage-2026-11-26.md).

**Slides:** [ms4-ci-cd-testing-v3.pptx](ms4-ci-cd-testing-v3.pptx), six slides: pipeline overview,
CI flow, test levels, coverage and lint gates, deployment on merge and pull requests
#17 to #30. Every slide includes speaker notes. Version 3 (November 28, 2026)
describes the trigger rules of the follow-up below: slides 1, 2 and 6 changed, and
its test counts and coverage remain those of run 45805523194.
The [v2 deck](ms4-ci-cd-testing-v2.pptx) and the [original deck](ms4-ci-cd-testing.pptx)
are preserved; their CI trigger descriptions describe the earlier recorded workflow.

## 3. Continuous Integration Setup

GitHub Actions workflow `Tests`, `ubuntu-latest`.

| Trigger | Jobs that run |
|---|---|
| `pull_request` | Jobs for the areas the diff touches. Shared wiring (`test.yml`, `reranker-training.yml`, `pytest.ini`, `ruff.toml`, `compose.yaml`, `.dockerignore`, lane and coverage scripts) runs all. Markdown-only runs none. |
| Every branch/tag `push` | All areas, including a branch without a PR and the final `main` commit after a merge. No merged-PR skip. |
| `workflow_dispatch` | All. |

An open PR branch produces a full push run and a filtered PR run. This adds CI
work compared with reusing PR checks, and validates the pushed/merged revision
without relying on a PR association or its check status. Every push includes
Markdown-only changes. Model/provider-dependent live tests remain opt-in.

Cost of a full run, measured on run 45805523194: 19 jobs and 983 job-seconds,
which is 27 runner-minutes when each job is rounded up to a whole minute. The
two full runs on `d1ca91e` below took 1,033 and 1,054 job-seconds, also 27
runner-minutes each.

| Job | Build | Lint and static checks | Tests |
|---|---|---|---|
| `changes` | | PR area selection (`dorny/paths-filter`); selects all areas on pushes/manual runs | |
| `lint` | | Ruff 0.17.6 (`ruff.toml`); `scripts/test_lanes.py check` | |
| `offline` | API, RAG and ML test and runtime images | Runtime-image audit | pytest lanes `api`, `rag`, `ml`, `--network none` |
| `ere-offline` | ERE pilot, pipeline and service images | Runtime-image audit | pytest lanes `ml-ere`, `ere-pipeline`, `ere`, `--network none` |
| `backend-coverage` | | 50% line-coverage floor | |
| `data-integrity` | | Data manifest and DVC pointer hashes | unittest |
| `infrastructure (<dir>)`, 7 | `npm ci` per Pulumi program | | Node test runner, Pulumi mocks |
| `frontend-coverage` | `npm ci` | Contract drift, oxfmt, oxlint, `tsc --noEmit` | Node test runner with coverage |
| `frontend-browser` | Production bundle, pinned Playwright image | | Playwright workflows and visual regression |
| `frontend-integration` | Web, API and ERE images (Compose) | | Playwright through Nginx → FastAPI → ERE |
| `frontend-security` | Runtime Nginx image | Dependency audit; Trivy 0.76.0, HIGH and CRITICAL | |
| `coverage-report` | | | Renders the coverage table |
| `tests-passed` | | | Gate: fails on any failed or cancelled job; skipped counts as passed |

**Reporting.** Every job is a check on the commit or pull request; `tests-passed` is
the one summary check. `coverage-report` writes the coverage table to the run summary
and to one updated comment on same-repository pull requests. Uploaded artifacts:
backend coverage receipts and `summary.json`, frontend and Pulumi `lcov.info`,
Playwright reports, Trivy scan JSON.

**Related workflows.** `Reranker training environment`
([reranker-training.yml](../../../../.github/workflows/reranker-training.yml)) checks
the locked training environment offline, on relevant pushes to any branch, PRs
and manual runs, including merges. Its push and PR path filters remain aligned.
`deploy-*.yml` is continuous deployment and outside these deliverables.

**Historical execution evidence (before this follow-up):**

| Run | Event | Commit | Result |
|---|---|---|---|
| [45705873237](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45705873237) | `pull_request` #26 | `cd8ec05` | 19 of 19 jobs passed |
| [45803447751](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45803447751) | `push`, merge of #26 | `dc18d33` | Test jobs skipped: "tested by pull request #26"; `tests-passed` passed |
| [45803479949](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45803479949) | `push`, merge of #25 | `6cbe4cf` | Test jobs skipped: "tested by pull request #25"; `tests-passed` passed |
| [45805523194](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45805523194) | `workflow_dispatch` | `6cbe4cf` | 19 of 19 jobs passed |

**Follow-up execution evidence (pull request #30, November 28, 2026):**

| Run | Workflow and event | Commit | Result |
|---|---|---|---|
| [46173904411](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46173904411) | `Tests`, `push` to `ci/test-every-push` before the pull request was opened | `d1ca91e` | 19 of 19 jobs passed |
| [46173946494](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46173946494) | `Tests`, `pull_request` #30; it changes shared wiring, so every area ran | `d1ca91e` | 19 of 19 jobs passed |
| [46173904478](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46173904478) | `Reranker training environment`, `push` | `d1ca91e` | Passed |
| [46173946482](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46173946482) | `Reranker training environment`, `pull_request` #30 | `d1ca91e` | Passed |

**Limits.**

- The rows above cover a branch push without a pull request and a pull request
  run. Not yet observed under the new rules: the push to `main` after a merge, a
  tag push, and a pull request run that filters to some areas only.
- Run 45805523194 tests the combined historical `6cbe4cf`. Its job counts and
  coverage figures are not measurements of the modified checkout.
- Required-check enforcement on `main` (branch protection) is not verified.

### MS4 requirement mapping

Quoted text is from MS4 objectives 3 (Continuous Integration) and 4 (Automated
Testing).

| Requirement | Implemented check | Manual reproduction |
|---|---|---|
| 3. "Implement CI using GitHub Actions or a similar tool" | GitHub Actions workflow `Tests` ([test.yml](../../../../.github/workflows/test.yml)) | Actions tab, `workflow_dispatch` |
| 3. "Automate building, linting, and testing on every commit or pull request" | Every branch/tag push runs all areas; pull requests run the areas they touch. Build: Docker test and runtime images, production web bundle. Lint: Ruff, oxlint, oxfmt and TypeScript. Test: every offline lane | `just check-all` |
| 4. "Unit tests ... for APIs and the front end" | pytest offline API/RAG/ERE lanes with recorded providers, contract and failure/recovery cases; Node tests for the frontend | `just test-api`, `just test-rag`, `just test-ere`, `just check-web` |
| 4. "End-to-end tests for APIs and the front end" | Argument and Discussion pipelines through the API with recorded providers; Playwright desktop/mobile workflows; isolated browser-to-Nginx-to-API-to-ERE checks | `make test-web-browser`; Compose commands below |
| 4. "All tests run automatically in the CI pipeline" | Every offline suite is a job that `tests-passed` requires. Tests that need the running stack or real providers are opt-in and no CI job runs them | `just check-all` |
| 4. "Results reported on every commit or pull request" | One check per job on each pushed commit and pull request, with `tests-passed` as the summary; run summary with the area table and coverage; one updated coverage comment on pull requests; uploaded reports | Commit status and Actions tab |
| Backend coverage at least 50% | Coverage receipts merged by `combine_backend_coverage.py --floor 50`; required by `tests-passed` | `just coverage` |
| Test strategy, tools and local instructions | This guide and `tests/README.md`, including explicit offline/live boundaries | Commands in section 5 |
| Prevent regression of CI triggers | `tests/unit/test_ci_workflows.py` executes the real area selector and guards trigger/final-gate wiring | API locked environment, `python -m pytest -q tests/unit/test_ci_workflows.py` |

**Local validation, November 26:** 34 tests passed in the existing API Python
3.13 environment: `test_ci_workflows.py`, `test_test_lanes.py`,
`test_backend_coverage.py` and `test_runtime_artifact_audit.py`.
`python scripts/test_lanes.py check` and `git diff --check` also passed.
The Ruff run was not executed because uv cache-access approval was declined;
the Docker daemon is unavailable, so container checks were not rerun.
Remote execution, cloud operations, independent model quality and course
acceptance remain separate evidence.

**Local validation, November 28** (rebased on `0a836d1`): the same four test
files passed again, 34 tests. `python scripts/test_lanes.py check`, Ruff 0.17.6
(`uvx ruff@0.17.6 check .`), actionlint (actionlint-py 1.7.12.25) on `test.yml`
and `reranker-training.yml`, and `git diff --check` passed. The API test image
built (`--target tests`) and the 15 workflow tests passed inside it with
`--network none`, which exercises the new `COPY` of the two workflow files. The
other Docker lanes, the frontend gate and the browser suites were not rerun
locally.

## 4. Automated Testing Implementation

| Level | Scope | Location | Tool | CI job |
|---|---|---|---|---|
| Unit | Backend functions and modules; API and RAG routes with dependencies replaced | `tests/unit/`, `tests/contracts/`, `tests/ml/` | pytest | `offline`, `ere-offline` |
| Unit | Frontend response mapping, workflow state, rendered components | `apps/web/tests/*.test.mjs` | Node test runner | `frontend-coverage` |
| Unit | Pulumi configuration and resource graph, no cloud credentials | `tests/` in each Pulumi directory | Node test runner, Pulumi mocks | `infrastructure` |
| Integration | Argument and Discussion pipelines through the API with recorded providers; retrieval over a temporary Chroma store; ERE service with its client | `tests/integration/`, `tests/ere/`, `golden_dataset/test_application.py` | pytest | `offline`, `ere-offline` |
| System | User flows on desktop and mobile Chromium, intercepted API responses, visual references | `apps/web/tests/e2e/` | Playwright 1.64.1 | `frontend-browser` |
| System | Browser → Nginx → FastAPI → ERE in an isolated Compose stack, recorded Jev and FRED responses | `apps/web/tests/integration/`, `tests/frontend_integration/` | Playwright 1.64.1 | `frontend-integration` |

Results from run 45805523194. Backend lanes mix unit and integration files, so counts
are per lane; [scripts/test_lanes.py](../../../../scripts/test_lanes.py) lists each
lane's files.

| CI job | Lane or suite | Result |
|---|---|---|
| `offline` | `api` | 5,271 passed |
| `offline` | `rag` | 111 passed, 2 skipped (need mounted reranker weights) |
| `offline` | `ml` | 6 passed |
| `ere-offline` | `ml-ere` | 43 passed |
| `ere-offline` | `ere-pipeline` | 248 passed |
| `ere-offline` | `ere` | 99 passed |
| `frontend-coverage` | Frontend unit | 124 passed |
| `infrastructure` | 7 Pulumi programs | 90 passed |
| `frontend-browser` | Workflows and visual regression | 30 passed |
| `frontend-integration` | Production path | 7 passed |
| `data-integrity` | unittest; manifest | 37 passed; 6,376 versioned files verified |

**Coverage.** coverage.py measures each backend lane
(`scripts/run_backend_coverage.py`). `backend-coverage` merges the reports with
`scripts/combine_backend_coverage.py --floor 50` and fails below 50% line coverage of
the API, RAG and ERE serving code. Frontend and Pulumi coverage are reported, not gated.

| Scope | Line coverage on `6cbe4cf` | Gate |
|---|---|---|
| Backend total | 95.1% (3,255 of 3,421) | ≥ 50%, passed |
| API | 94.8% | |
| RAG | 96.3% | |
| ERE | 97.8% | |
| Frontend | 88.1% | Not gated |
| Pulumi | 99.1% | Not gated |

Full report: [coverage-2026-11-26.md](coverage-2026-11-26.md).

## 5. Test Documentation

**Strategy.** Offline and deterministic by default. Unit and integration tests run in
locked Docker images with networking disabled; Jev, FRED, Vertex AI and Hugging Face
are replaced by recorded responses, fakes or mocks. System tests drive the built
frontend in a real browser. Tests against the running stack or real providers
(`tests/e2e/`, `tests/smoke/`, `tests/integration/test_catalog_retrieval.py`) need
`ANTAGONIST_LIVE_TESTS=1` and no CI job runs them. A CI pass is evidence about code
paths, not model quality or provider availability.

**Tools.**

| Purpose | Tool |
|---|---|
| Python tests, coverage | pytest, coverage.py |
| Python lint | Ruff 0.17.6 |
| Frontend unit tests, coverage | Node 22 test runner |
| Frontend lint, format, types | oxlint, oxfmt, TypeScript |
| Browser tests | Playwright 1.64.1 |
| Infrastructure tests | Node test runner with Pulumi mocks |
| Test environments | Docker, Docker Compose |
| Image scan | Trivy 0.76.0 |
| CI | GitHub Actions |

### Manual test commands

**Run locally.** Requires Docker with Compose, `just` or `make`, `uv` and Node 22.
There is no root Python environment. Run from the repository root.

```powershell
just check-all          # Ruff, lane check, all offline Docker lanes, frontend gate, Pulumi tests
just lint               # uvx ruff@0.17.6 check .
just test-lanes         # every test file belongs to exactly one lane
just test-api           # one lane; also test-rag, test-ml, test-ml-ere, test-ere, test-ere-pipeline
just check-web          # frontend contracts, format, lint, types, unit tests, build
just test-infra         # Pulumi program tests
just coverage           # backend coverage with the 50% floor
make test-web-browser   # Playwright workflows and visual regression

# Production path: browser -> Nginx -> FastAPI -> ERE
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml up --build --abort-on-container-exit --exit-code-from browser
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml down --volumes
```

`make check-all`, `make lint`, `make test-lanes` and `make test-infra` are equivalent.
`check-all` does not run the browser suites, coverage floor, data-integrity or image scan.

**Detail.**

- [Testing strategy](../../../../tests/README.md#testing-strategy)
- [Test map](../../../../tests/README.md#test-map): what each test file checks
- [Backend coverage](../../../../tests/README.md#backend-coverage-and-discussion-infrastructure)
- [Frontend workflow and production-path checks](../../../../tests/README.md#frontend-workflow-and-production-path-checks)
- [Offline ERE checks](../../../../tests/README.md#offline-ere-checks)
- [When CI runs and which jobs a change triggers](../../../../CONTRIBUTING.md#validation-before-publication)
