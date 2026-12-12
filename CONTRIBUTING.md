# Contributing to The Antagonist

The backend line-coverage minimum is **70%**. GKE release and model-promotion
procedures are documented in the [MS5 runbook](infra/runbooks/ms5-release-automation.md).

Work in the `the-antagonist` repository. Use a focused branch and review the diff
before publication to `main`. Keep changes within the agreed scope and distinguish
implemented behavior from demos, historical results and planned capabilities.

## Validation before publication

Run the relevant checks in the [test guide](tests/README.md). The Tests workflow
runs on every branch/tag push, on pull requests and on manual dispatch. Every push,
including the final `main` commit after a merge, runs all areas. Its first job,
`changes`, selects which areas a pull request touched, and most PR test jobs run only
for their area: `lint`; `offline`, `ere-offline` and `backend-coverage` (backend);
`data-integrity`; `frontend-coverage`, `frontend-browser`, `frontend-integration`
and `frontend-security` (frontend); and `infrastructure`, a matrix with one check
per changed Pulumi directory, named `infrastructure (<dir>)`. `coverage-report` posts
the coverage comment. `frontend-integration` runs on every PR, including Markdown-only PRs.
`reranker-pipeline` tests the separate Vertex training/publishing package when its
inputs change. Every push still runs all areas. Pushes, manual runs and PR changes to shared wiring (`test.yml`,
`reranker-training.yml`, release workflows, `pytest.ini`, `ruff.toml`,
`compose.yaml`, `.dockerignore` and the test-lane and coverage scripts) run every
job. The final `tests-passed` job fails if any job failed and treats skipped jobs
as passing; require only that check in branch protection. A push on a branch with
an open PR gets both a full push run and the filtered PR run. The area paths are
in the `changes` job of [test.yml](.github/workflows/test.yml). Run `just check-all` (or
`make check-all`) to repeat the offline CI checks locally: Python lint, the
test-lane check, every Docker test lane (`api`, `rag`, `ml`, `ml-ere`, `ere`,
`ere-pipeline`) with the frontend build checks, and the Pulumi program tests.
For Python changes, run `just lint` (or `make lint`), which runs
`uvx ruff@0.17.6 check .` with the root `ruff.toml`; only linting is enforced,
not `ruff format`. Pulumi program tests run with `npm test` in each stack
directory. Every test file must belong to exactly one lane in `scripts/test_lanes.py`. Files
under `tests/unit`, `tests/contracts`, `tests/discussion` and `tests/ml` join a
default lane automatically; a new file elsewhere under `tests/` must be assigned
there. Check this with `python scripts/test_lanes.py check` (`just test-lanes`) and
`tests/unit/test_test_lanes.py`.
The independent `data-integrity` job checks the versioned
source-data inventory and DVC pointer bytes without credentials; it does not prove
cloud availability. Run `python scripts/check_data_integrity.py` locally and see
the [data guide](data/README.md) before intentionally refreshing its manifest.
The separate `ere-offline` job installs the optional scientific dependencies and
tests the offline ERE pilot without network access. Its Docker target and local
equivalent are documented in the [test guide](tests/README.md#offline-ere-checks).
The separate, path-filtered
[reranker training workflow](.github/workflows/reranker-training.yml) checks the
locked training environment and data boundaries offline on relevant pushes to any
branch, PR updates and manual runs, including merges. These are offline checks,
not automatic model retraining or deployment.
For frontend changes, run `npm run check` and `npm run audit:check` in `apps/web`
(in CI, `frontend-coverage` runs the checks natively once and the Docker jobs only
build; `docker compose build web` still runs the full gate locally), then the pinned browser checks and isolated production-path smoke test. Review
intentional screenshot changes; CI must not regenerate its own baselines.

The November 26 MS4 CI follow-up removes the merged-PR skip and expands the Tests
push trigger to every branch/tag. This validates branch pushes without PRs and
the final merged commit independently of prior PR results. PR #22 had removed
the main push trigger; #26 (first reviewed as #23) restored it while skipping
merged PRs. Those changes remain historical records. Local workflow regression
tests do not establish a GitHub run; the first hosted runs of these rules are
recorded in the [MS4 CI record](docs/milestones/ms4/ci-and-testing/README.md).
On October 17, 2026, the private
repository's plan returned HTTP 403 for branch protection. That dated result does
not establish the current account settings. Verify checks before publishing, and
claim required-check merge enforcement only when current settings confirm it.

## Contracts, dependencies and documentation

- Update contract producers and consumers together, including schema exports,
  generated frontend types and their checks. See [contracts](packages/contracts/README.md).
- Use committed uv/npm lockfiles. Review dependency and digest changes along with
  their consumers; keep the reserved navigation menu and optional demo WebMCP tools
  unless their removal is explicitly agreed.
- Update current setup, architecture and capability documentation with behavior
  changes. Preserve dated results as history and link their replacement.
- Keep secrets out of Git, images, frontend variables and logs. Do not import
  production code from `experiments/`.
- Record actual test evidence and limitations. Synthetic tests do not prove live
  provider health, independent model accuracy or teammate approval.

Current MS3 work follows the [implementation plan](docs/milestones/ms3/PLAN_ms3_v2.md):
Pam owns cloud deployment; Harel and Martin share the remaining implementation.
Choose task leads and reviewers within that allocation. Planned capabilities
remain planned until their implementation and validation are recorded.

Publishing to `main` is separate from milestone submission. The frozen
`milestone2` branch and its submission procedure are historical MS2 records;
preserve their submitted version rather than applying that procedure to new work.
