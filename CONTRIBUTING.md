# Contributing to The Antagonist

Work in the `the-antagonist` repository. Use a focused branch and review the diff
before publication to `main`. Keep changes within the agreed scope and distinguish
implemented behavior from demos, historical results and planned capabilities.

## Validation before publication

Run the relevant checks in the [test guide](tests/README.md). The current Tests workflow has eight jobs: `offline`, `ere-offline`,
`data-integrity`, `infrastructure`, `frontend-browser`, `frontend-integration`,
`frontend-security` and `backend-coverage`. The independent `data-integrity` job checks the versioned
source-data inventory and DVC pointer bytes without credentials; it does not prove
cloud availability. Run `python scripts/check_data_integrity.py` locally and see
the [data guide](data/README.md) before intentionally refreshing its manifest.
The separate `ere-offline` job installs the optional scientific dependencies and
tests the offline ERE pilot without network access. Its Docker target and local
equivalent are documented in the [test guide](tests/README.md#offline-ere-checks).
The separate, path-filtered
[reranker training workflow](.github/workflows/reranker-training.yml) checks the
locked training environment and data boundaries offline.
For frontend changes, run `npm run check` and `npm run audit:check` in `apps/web`,
then the pinned browser checks and isolated production-path smoke test. Review
intentional screenshot changes; CI must not regenerate its own baselines.

GitHub Actions runs on pushes and pull requests. On October 17, 2026, the private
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
