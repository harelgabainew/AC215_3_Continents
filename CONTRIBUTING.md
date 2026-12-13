# Contributing to The Antagonist

Start from a current branch and inspect the checkout for local changes. Keep personal output, experiments and credentials out of the proposed diff. Use the [documentation index](docs/README.md) to find the component that owns a behavior.

## Validation before publication

| Change | Local checks |
| --- | --- |
| Documentation | Resolve relative links and incoming anchors. Check commands and diagrams against the current code. |
| Python service or tests | `just lint`, `just test-lanes` and the relevant service lane |
| Shared contracts | Regenerate schemas and browser types. Verify Python and web consumers together. |
| Browser behavior | `just check-web` and `just test-e2e`. Review visual changes before updating snapshots. |
| Infrastructure | `just test-infra` and the appropriate stack preview with approved credentials |
| Data or model inputs | `python scripts/check_data_integrity.py` and the relevant training or model tests |

Use [the test guide](tests/README.md) for exact coverage boundaries. Every push runs full CI. PRs select affected areas and always run browser-to-API integration. The backend coverage floor is 70%. A push to main can deploy the app through the [release workflow](infra/runbooks/ms5-release-automation.md).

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

## Ownership and evidence

Use the [team record](docs/team/README.md) for responsibility boundaries. Keep [milestone evidence](docs/milestones/README.md) reachable from the submitted tree. Record the revision, actual checks, limitations and authorship. Preserve the [completed review](docs/milestones/ms3/audit/README.md) and its original target.
