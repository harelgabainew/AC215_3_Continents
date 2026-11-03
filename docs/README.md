# Documentation index

Start with the [root README](../README.md) for setup and supported claims, the
[October 17 frontend release](milestones/ms2/frontend-integration-2026-10-17.md) for
the canonical interface and checks, and the
[October 16 backend/model integration](milestones/ms2/integration-update-2026-10-16.md)
for the preceding implementation record.

| Guide | Purpose |
|---|---|
| [Milestone 3 implementation plan](milestones/ms3/PLAN.md) | ERE scope, evaluation, cloud workflow, owners, schedule and acceptance criteria |
| [Technical architecture](architecture/current-technical-architecture.md) | Components, storage, frontend boundaries, models, containers and interfaces |
| [Pipeline logic and flow](architecture/claim-verification-flow.md) | Request decisions, calculations, verdict meanings and worked examples |
| [Active reranking and classifier retirement](milestones/ms2/reranker-active.md) | Current behavior, before/after tests, measured gains/regressions and rollback |
| [Semantic grounding experiments](../experiments/harel/semantic-grounding-2026-10/README.md) | A/B/C/D comparisons, data origins, failures and limits |
| [Frontend guide](../apps/web/README.md) | Live/demo capabilities, code layout, local development and browser checks |
| [Engineering](engineering/README.md) | Environment, cleanup decisions and maintenance |
| [Test guide](../tests/README.md) | Offline, browser, isolated integration and opt-in live checks |
| [Startup](../infra/runbooks/startup.md) and [troubleshooting](../infra/runbooks/troubleshooting.md) | Local Docker operation |
| [Decisions](decisions/README.md) | Implementation choices and superseded records |

The [SRS](SRS.md), [project guide](PROJECT_GUIDE.md) and [tracker](PROJECT_TRACKER.md)
retain their dated planning baseline and link to subsequent implementation
evidence. Planned rows are not current runtime status. Publishing development
work does not establish team acceptance, independent evaluation or milestone
submission.
