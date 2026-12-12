# Documentation index

Start with the [root quickstart](../README.md#setup-and-installation). Current
guides describe implemented behavior; milestone records preserve dated evidence.

## Current implementation and operations

| Topic | Authoritative guide |
| --- | --- |
| Deployment and request diagrams | [System overview](architecture/system-overview.md) |
| Architecture and boundaries | [Technical architecture](architecture/current-technical-architecture.md), [Claim verification](architecture/claim-verification-flow.md), [Discussion](architecture/discussion-verification-flow.md) |
| Offline demonstration | [Fixture scope and startup](../demo/offline/README.md) |
| Live local application | [Startup runbook](../infra/runbooks/startup.md), [credentials](../infra/runbooks/credentials.md) |
| Tests and contribution | [Test guide](../tests/README.md), [contributing](../CONTRIBUTING.md) |
| Contracts and data | [Contract guide](../packages/contracts/README.md), [data inventory](../data/README.md) |
| Release and rollback | [GKE release automation](../infra/runbooks/ms5-release-automation.md) |
| Monitoring | [GKE alerts](../infra/runbooks/gke-alerts.md) |
| Confidence, authentication and history | [Safeguards](engineering/ms4-review-safeguards.md) |
| Demonstration example | [AI and the economy](engineering/ai-economy-demo-2026-12-12.md) |
| Active training | [Training workspace index](../experiments/README.md) |

## Requirements, review and history

- [MS5 engineering and submission evidence](milestones/ms5/README.md)
- [MS4 application design](milestones/ms4/application-design/README.md) and
  [presentation](milestones/ms4/presentation/README.md)
- [Milestone index](milestones/README.md), [project tracker](PROJECT_TRACKER.md)
  and [team responsibilities](team/README.md)
- [Finished MS3 plan audit](milestones/ms3/audit/README.md) and its pinned baseline
- [Historical research archive](../archive/README.md)
- [Phase 1 safety audit](engineering/v1-consolidation-phase1-2026-12-12.md)
- [V1 consolidation changes and verification](engineering/v1-consolidation-phase2-2026-12-12.md)
- [Full local QA, fixes and live-check limits](engineering/v1-full-qa-2026-12-12.md)

Earlier status banners and historical README versions remain at the archive tag.
They are not current deployment claims. No presentation, rubric deliverable or
teammate approval is inferred from this documentation consolidation.

## Documentation maintenance

Give each document a clear role rather than copying the whole plan into every
README. The executable code/contracts/locks establish what is implemented; current
guides explain it; plans describe intended work; evidence records establish what
was actually tested or observed at a particular time.

- Label meaningful scope as **current implementation**, **proposed**, **historical**
  or **scaffold**. State the relevant code/evidence reference and date when checking
  current behavior. Editing prose alone does not establish a new verification date.
- Keep setup and command details in component/runbook guides, tasks in the tracker,
  requirements in the SRS and MS3 scope in the active plan. Link these authorities
  instead of duplicating counts, versions and owner assignments everywhere.
- Distinguish implementation, test evidence, review, team agreement and submission.
  No directory, placeholder, passing mock or publication proves all five.
- Preserve dated results, dataset origins, failures, hashes and authorship. Add a
  supersession/current-use note when needed; do not rewrite an earlier experiment
  to make later changes appear to have existed then.
- Keep the November 3 audit plan and Harel's original observations unchanged. Harel
  is the sole MS3 plan audit reviewer and has finished; no additional audits are
  required. Any optional discussion follows the [audit workflow](milestones/ms3/audit/README.md).
- Check local links and fragments after edits or moves. Inspect commands against
  actual entrypoints. For implementation changes, run the relevant tests and record
  their real scope; for documentation-only changes, do not invent application runs.
- Use the implemented ERE service, cloud-stack and pipeline guides for existing
  commands. Add forecasting/model-evaluation documents only with corresponding
  decisions, implementation or measurements. The forecasting decision record is
  still unfilled; deployed selection reports do not establish forecasting results.

Current working ownership is in the [team map](team/README.md). Publication to
`main`, independent acceptance and a milestone's submitted commit are separate
records. Unknown approvals or receipts stay unknown.
