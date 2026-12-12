# Documentation index

**December 12 MS4 review closure:** [local fixes, tests and cloud blocker](milestones/ms5/MS4_REVIEW_CLOSURE_2026-12-12.md).
Includes [offline startup](../demo/offline/README.md), [confidence/security](engineering/ms4-review-safeguards.md)
and [GKE alert operations](../infra/runbooks/gke-alerts.md).

**December 12 MS2 feedback review:** [submitted-commit comparison and lessons for MS5](milestones/ms5/MS2_FEEDBACK_REVIEW_2026-12-12.md).
Separates addressed feedback from unverified presentation and submission follow-through.

**December 12 final-submission QA:** [course requirements, test results, container fix and submission checklist](milestones/ms5/FINAL_QA_2026-12-12.md).
Local candidate; distinguishes deployed main from pending changes and unverified deliverables.

**December 12 local AI-economy example:** [four perspectives, source checks and presentation guide](engineering/ai-economy-demo-2026-12-12.md).
Includes a small correction separating speaker stance from proposition-level uncertainty.

**December 12 public access follow-up:** [access policy, missing-report explanation and demo comparison](engineering/public-access-discussion-2026-12-12.md).

**December 12 UI integration:** [scope, compatibility fixes and local verification](engineering/ui-integration-2026-12-12.md)
records the merge of Martin's UI onto the current MS5 backend and release baseline.

**December 12:** [MS5 engineering status](milestones/ms5/README.md),
[actual GKE deployment and release procedures](../infra/runbooks/ms5-release-automation.md),
and [coverage gaps](milestones/ms5/UNTESTED_CODE.md). Earlier checkpoint notes below
are historical; use the MS5 evidence record for current execution status.

**December 3 synchronization:** start with the [main/MS4 review](milestones/ms4/documents/MAIN_SYNC_REVIEW_2026-12-03.md).
It covers the new UI and checkpoints, reranker automation and active cloud
configuration, the comments-only input repair, and the retained submission package.
The full local profile remains shadow. Validation for this pass is local and CI;
earlier cloud observations and the PowerPoint remain dated December 1 evidence.

**Current release and submission, December 1:** start with the
[release record](milestones/ms4/documents/RELEASE_RECORD.md),
[current application design](milestones/ms4/application-design/README.md),
[MS3-style submission deck and notes](milestones/ms4/presentation/README.md), and
[full local startup](../infra/runbooks/startup.md). Claim/Discussion preparation,
reports and ERE v3 were enabled and exercised in the hosted release; reranking is
shadow. Earlier dated checkpoint notes below describe their original validation
scope, not the current deployment inventory. Independent semantic acceptance
and ERE held-out evaluation remain open.

**December 1 Phase 6:** [Implementation and measured limitations](milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md),
[pinned ERE adoption](milestones/ms4/documents/PHASE6_ERE_BRANCH_REVIEW.md),
[reranker comparison](milestones/ms4/documents/PHASE6_RERANKER_COMPARISON.md), and
[independent rollout/rollback](../infra/runbooks/phase6-model-rollout.md).
Local validation and existing-cloud inspection are separate; hosted v3 acceptance
remains pending deployment. Earlier status notes retain their dated scope.

**December 1 branch preparation:** [Checks, publication scope and deployment handoff](milestones/ms4/documents/PHASE5_BRANCH_READINESS.md). No commit or push yet.

**Latest review candidate:** Harel selected A. [Finding-first implementation and fresh validation](milestones/ms4/documents/PHASE5_OPTION_A_IMPLEMENTATION.md) records the redesigned Assessment/Perspectives, prompt changes, preserved workflow and remaining classification limits. Implemented locally; awaiting his review, not pushed or deployed.

**December 1 Phase 5 local implementation:** [Cases, coverage and Claim assessment](milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md)
adds source-specific supporting/opposing cases, computed coverage, an arbiter
comparison and a durable two-sentence Claim assessment. The evidence-first and
optional recovery flow is preserved. Offline suites and bounded real-provider
checks passed after documented fixes; uncertain classification and general semantic
limits remain. Enabled locally for review, default-off for cloud; not pushed or
deployed. Earlier dated status notes below retain their historical scope.

**Phase 4 local candidate:** [Shared Discussion preparation and cloud execution definitions](architecture/discussion-preparation-flow.md) are implemented behind default-off flags. Offline validation is complete; real-provider/cloud acceptance is deferred at Harel's request. [Branch publication and local handoff](milestones/ms4/documents/PHASE4_PUBLICATION_HANDOFF.md) records passing CI at `210ff44`; no cloud deployment is implied.

**November 21 current status:** [MS4 completed work, original-plan gaps and teammate deployment request](milestones/ms4/documents/STATUS_MS4.md).
Discussion Live is published with passing CI; ERE research, independent evaluation,
production monitoring, cloud validation and submission work remain partial/open.
This does not change existing team assignments or the finished MS3 audit.

**Maintained guide · reconciled November 12, 2026 against `main` at `7c8cf18`.**
This source/documentation pass is not a new runtime or cloud test.
The initial November 4 documentation review inspected
`f1ca95c980204439a7258d7d0b641edbd41e0105`; that commit adds the MS3 plan without
changing application code. The subsequent [readiness review](engineering/test-coverage-review-2026-11-04.md)
records the test/CI fixes and actual executed checks. Documentation review alone
is not a runtime test run.

## Start here

**November 29 Discussion cloud deployment:** Discussion, dispatch and synthesis are
enabled on the `dev` API stack. Start with the
[deployment record](milestones/ms4/evidence/discussion-cloud-deploy-2026-11-29/README.md).
Hosted acceptance checks, the semantic gate and broader model-quality acceptance
remain open.

**November 21 Discussion Live follow-up:** the [current workflow](architecture/discussion-verification-flow.md)
and [release evidence](milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/README.md)
record the enabled bounded local preview, matching UI, real Load example, five
actual development jobs with all 15 report roles completed, and residual wording
and interpretation limitations. Earlier failed attempts are preserved. See the
[operations runbook](../infra/runbooks/discussion.md) and
[existing-team cloud handoff](../infra/runbooks/discussion-cloud-handoff.md).
Cloud state/IAM access, hosted execution and broader model-quality acceptance
remain open. Existing demos are preserved.

**MS4 planning, November 16:** the [implementation plan](milestones/ms4/documents/PLAN_MS4.md)
and [collected requirements](milestones/ms4/documents/MS4_NOTES.md) now describe the requested
next milestone. They are proposals and inputs, not changes to the implemented
architecture or new validation evidence.

1. [Root README](../README.md): what runs, setup, examples and dated validation.
2. [Current architecture](architecture/current-technical-architecture.md) and
   [verification flow](architecture/claim-verification-flow.md): implemented boundaries.
3. [MS3 plan](milestones/ms3/PLAN_ms3_v2.md): remaining MS3 forecasting/cloud/explanation work; argument integration has its own implementation record.
4. [Project tracker](PROJECT_TRACKER.md) and [team map](team/README.md): status,
   responsibilities, open decisions and handoffs.
5. [Agent guide](../AGENTS.md), [contributing](../CONTRIBUTING.md) and
   [tests](../tests/README.md): working conventions and relevant validation.

Current argument behavior is documented in the [argument flow](architecture/argument-verification-flow.md);
MS2 walkthroughs are historical references.
Optional ERE context is implemented in the [service](../services/ere/README.md)
and recorded in [stage 3 evidence](milestones/ms3/evidence/ere-stage3-2026-11-06/README.md);
held-out forecasting remains unfinished. The
[November 11 cloud evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records deployed services, Firebase sign-in/Hosting, live API calls, correlated
logs and a successful Vertex ERE pipeline. Cloud MiniLM reranking is off;
W&B tracking and Vertex MiniLM training remain open.
The [Martin review handoff](milestones/ms3/ERE_MARTIN_REVIEW.md) explains the
notebook-to-application changes, evidence and remaining modeling decisions.

New local candidate: [Claim preparation and clarification](architecture/claim-preparation-flow.md), with [Phase 3 implementation/validation evidence](milestones/ms4/documents/PHASE3_IMPLEMENTATION_REPORT.md). Default off; live acceptance is still open.

## Current implementation and operations

| Guide | Responsibility |
|---|---|
| [Technical architecture](architecture/current-technical-architecture.md) | Active services, modules, storage and interfaces |
| [Verification flow](architecture/claim-verification-flow.md) | Jev extraction, typed grounding, observations, independent verdicts and relationship gates |
| [Discussion flow](architecture/discussion-verification-flow.md) | Source attribution, durable stages, complete evidence, optional cases/arbiter, partial results and release limits |
| [Contracts](../packages/contracts/README.md) | Executable schema authority, generated consumers and compatibility |
| [Frontend](../apps/web/README.md), [API](../services/api/README.md), [RAG](../services/rag_api/README.md), [ML](../ml/README.md) | Component behavior, commands and implementation limits |
| [Cloud evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md), [web deployment](../apps/pulumi/README.md), [auth](../services/auth/pulumi/README.md), [Vertex pipeline](../services/ere/vertexpipeline/README.md) | Dated deployed resources, access, ERE workflow and remaining training/serving limits |
| [Environment](engineering/environment-setup.md) | Per-project locks, toolchains and platform notes |
| [Startup](../infra/runbooks/startup.md), [troubleshooting](../infra/runbooks/troubleshooting.md), [restore](../infra/runbooks/restore.md), [credentials](../infra/runbooks/credentials.md) | Implemented local procedures |
| [Discussion operations](../infra/runbooks/discussion.md) | Optional worker/SQLite startup, Vertex credentials, redacted traces, cloud preparation and rollback |
| [Test guide](../tests/README.md) and [script inventory](../scripts/README.md) | Actual checks, opt-ins and evidence limits |
| [Research index](research/README.md) | Model/data cards, dated evaluation and reproducibility |
| [Current data inventory](data-inventory.md) and [versioning guide](../data/README.md) | Exact observed datasets/artifacts, Git integrity checks, DVC recovery and publication status |

## Requirements, active planning and history

| Guide | Responsibility |
|---|---|
| [SRS](SRS.md) | Requirements, phase/status mapping and original requirement identities |
| [Project guide](PROJECT_GUIDE.md) | Collaboration, implementation and handoff workflow |
| [Tracker](PROJECT_TRACKER.md) | Current task status and evidence; historical boards remain recoverable |
| [MS3 index](milestones/ms3/README.md) | Current plan, method decision and earlier plan versions |
| [Harel's completed audit](milestones/ms3/audit/README.md) | Sole MS3 plan review, original reasoning and pinned review target; optional discussion record |
| [UI decisions](product/ui-decisions.md) | Current live/demo behavior and accepted interface decisions |
| [Decision records](decisions/README.md) | Dated rationale, supersession and genuine open confirmations |
| [Milestone records](milestones/README.md) | Historical evidence and future candidate scope |
| [Experiments](../experiments/README.md) | Isolated investigations with original findings and limitations |
| [Archive policy](archive/README.md), [meetings](meetings/README.md), [references](references/README.md) | Provenance, recorded decisions and source material |

The October 16/17 integration reports, MS2 presentation notes and earlier model
experiments are historical records. Start from maintained guides for current
commands; use a report's pinned checkout to reproduce its original behavior.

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
