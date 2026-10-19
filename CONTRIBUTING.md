# Contributing to The Antagonist

Work in the `the-antagonist` repository. Use a focused branch and review the diff
before publication to `main`. Keep changes within the agreed scope and distinguish
implemented behavior from demos, historical results and planned capabilities.

## Validation before publication

Run the relevant checks in the [test guide](tests/README.md). The four CI jobs are
`offline`, `frontend-browser`, `frontend-integration` and `frontend-security`.
For frontend changes, run `npm run check` and `npm run audit:check` in `apps/web`,
then the pinned browser checks and isolated production-path smoke test. Review
intentional screenshot changes; CI must not regenerate its own baselines.

GitHub Actions runs on pushes and pull requests. On October 17, 2026, the private
repository's plan returned HTTP 403 for branch protection. Required-check merge
enforcement is therefore not configured; verify checks manually before publishing.
Do not describe repository settings as enforced until they are enabled.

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

Publishing to `main` is separate from milestone submission. Follow
[the project guide's submission procedure](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/PROJECT_GUIDE.md) for the frozen
`milestone2` branch and record its submitted hash outside that frozen tree.
