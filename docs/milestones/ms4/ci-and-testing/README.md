# MS4 CI and testing

**Status:** current implementation, checked November 26, 2026 against `main` at
`6cbe4cf`. MS4 record for deliverables 3, 4 and 5. The authorities are
[test.yml](../../../../.github/workflows/test.yml),
[scripts/test_lanes.py](../../../../scripts/test_lanes.py) and the
[test guide](../../../../tests/README.md); where this page differs, they are right.

**Evidence:** [run 45805523194](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45805523194),
a manual `Tests` run on `6cbe4cf` after pull requests #26 and #25 merged. 19 of 19
jobs passed. Coverage from that run: [coverage-2026-11-26.md](coverage-2026-11-26.md).

**Slides:** [ms4-ci-cd-testing-v2.pptx](ms4-ci-cd-testing-v2.pptx), seven slides: pipeline overview,
CI flow, test levels, coverage and lint gates, deployment on merge, pull requests
#17 to #26, and proposed Dockerfile linting. Every slide includes speaker notes.
The [original deck](ms4-ci-cd-testing.pptx) is preserved.

## 3. Continuous Integration Setup

GitHub Actions workflow `Tests`, `ubuntu-latest`.

| Trigger | Jobs that run |
|---|---|
| `pull_request` | Jobs for the areas the diff touches. Shared wiring (`test.yml`, `pytest.ini`, `ruff.toml`, `compose.yaml`, `.dockerignore`, lane and coverage scripts) runs all. Markdown-only runs none. |
| `push` to `main` | All, unless GitHub links the commit to a pull request merged into `main`, whose run already tested it. A failed lookup runs all. |
| `workflow_dispatch` | All. |

| Job | Build | Lint and static checks | Tests |
|---|---|---|---|
| `changes` | | Area selection from the diff (`dorny/paths-filter`), merged-PR lookup | |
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
the locked training environment offline, path-filtered, with the same push rule.
`deploy-*.yml` is continuous deployment and outside these deliverables.

| Run | Event | Commit | Result |
|---|---|---|---|
| [45705873237](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45705873237) | `pull_request` #26 | `cd8ec05` | 19 of 19 jobs passed |
| [45803447751](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45803447751) | `push`, merge of #26 | `dc18d33` | Test jobs skipped: "tested by pull request #26"; `tests-passed` passed |
| [45803479949](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45803479949) | `push`, merge of #25 | `6cbe4cf` | Test jobs skipped: "tested by pull request #25"; `tests-passed` passed |
| [45805523194](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/45805523194) | `workflow_dispatch` | `6cbe4cf` | 19 of 19 jobs passed |

**Limits.**

- No commit has been pushed to `main` without a pull request since #26, so that
  path (run all) has not been observed in a real run.
- Pull requests merged in sequence are each tested alone. Run 45805523194 is the
  test of the combined `6cbe4cf`.
- Required-check enforcement on `main` (branch protection) is not verified.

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

### Proposed Dockerfile linting

Keep Ruff for Python and oxlint for frontend JavaScript/TypeScript. Add
[Hadolint](https://github.com/hadolint/hadolint) alongside them to check Dockerfile
instructions and shell commands inside `RUN` through ShellCheck. It can catch
problems such as an untagged base image, a relative `WORKDIR` and unsafe shell
quoting before an image is built. Trivy continues to scan built images for known
vulnerabilities; that is a separate check.

**Status: proposed only.** Hadolint is not configured in this repository or any
CI job, and no Hadolint result is included in the recorded 19-job run. The local
PATH check on November 26 also found no Hadolint executable.

After choosing and pinning a Hadolint version or image digest, the proposed
runtime-Dockerfile invocation is:

```text
hadolint services/api/Dockerfile services/rag_api/Dockerfile services/ere/Dockerfile ml/Dockerfile apps/web/Dockerfile
```

A future CI step should report findings through the existing `tests-passed` gate.
That implementation and its validation remain pending. Experiment Dockerfiles
would need an explicit scope decision before joining this gate.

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
