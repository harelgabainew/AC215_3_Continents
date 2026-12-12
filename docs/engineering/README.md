# Engineering guides

- [Agent onboarding](../../AGENTS.md) and [documentation maintenance](../README.md#documentation-maintenance): authoritative entrypoints, current/planned/history labels and evidence-preserving updates.
- [Environment setup](environment-setup.md): tested runtimes, lockfiles, local commands, lint and the full offline check.
- [Frontend component review](frontend-component-review.md): approved removals, retained components, styling decisions and baseline evidence.
- [Frontend implementation guide](../../apps/web/README.md): source boundaries, API/demo behavior, browser checks, security exception and image maintenance. Includes a [root-file inventory](../../apps/web/README.md#frontend-root-files) and [generated-file cleanup guide](../../apps/web/README.md#generated-files-and-safe-cleanup) for the code walkthrough.
- [Test guide](../../tests/README.md): checks and their evidence limits.
- [V1 full local QA](v1-full-qa-2026-12-12.md): clean-source checks, coverage, security, live-provider receipts and limitations.
- [ERE application integration](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md): exact-profile mapping, preserved factual results, contract 0.10.0, Docker/browser/live checks and remaining forecasting/cloud limits.
- [Cloud deployment evidence](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md): deployed services/auth/Hosting, real factual API check, Cloud Logging trace, succeeded Vertex ERE pipeline and explicit training/serving limits.
- [November 4 coverage review](test-coverage-review-2026-11-04.md): reproduced failures, fixes, measured checks and remaining coverage gaps before MS3.
- [Argument documentation review](argument-documentation-review-2026-11-04.md): reconciled current guides, preserved historical records and remaining acceptance boundaries.
- [Continuous deployment](../../infra/runbooks/ms5-release-automation.md): exact-commit CI gates, image releases, Pulumi GKE deployment and post-deploy smoke checks. The [CI bootstrap stack](../../infra/ci/pulumi/README.md) provides keyless GCP access.
- [Contributing](../../CONTRIBUTING.md): coordinated changes and publication checks.
- [Startup](../../infra/runbooks/startup.md) and [troubleshooting](../../infra/runbooks/troubleshooting.md): Docker operation.

These guides describe local workflows and the separately recorded cloud deployment.
Under the [current allocation](../team/README.md),
Pam owns cloud execution/deployment and Harel/Martin share application/model
work. Independent setup rehearsal and team acceptance require their own evidence.
Historical component-cleanup records preserve earlier decisions; they are not new
instructions to delete retained code.
