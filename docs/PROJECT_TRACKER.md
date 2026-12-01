# The Antagonist — living project tracker

**November 30 local Phase 4 candidate:** [Implementation and offline verification](milestones/ms4/documents/PHASE4_IMPLEMENTATION_REPORT.md) connects shared preparation to Discussion, clarification/partial evidence, inferred or selected topics, and private Claim dispatch definitions. Harel deferred real-provider validation; cloud acceptance and Phase 3 grounding quality remain open. The branch work is uncommitted/unpublished and default off. This does not change team assignments or historical audit status.

**November 21 evaluation-set follow-up:** a [40-case synthetic acceptance candidate](../golden_dataset/discussions/acceptance-v1/README.md)
is frozen with separate proposed annotations, two-reviewer/adjudication records,
lexical overlap screening and offline scoring safeguards. No provider call was
made; independent human labels, numerical evidence and acceptance execution remain
open. See [the creation checks](milestones/ms4/evidence/discussion-acceptance-set-2026-11-21/README.md).

**November 21 current status:** [MS4 completed work, original-plan gaps and teammate deployment request](milestones/ms4/documents/STATUS_MS4.md).
Discussion Live is published with passing CI; ERE research, independent evaluation,
production monitoring, cloud validation and submission work remain partial/open.
This does not change existing team assignments or the finished MS3 audit.

**November 29 Discussion cloud deployment:** Pam enabled Discussion, dispatch and
synthesis on the `dev` API stack through pull request #31. The
[deployment record](milestones/ms4/evidence/discussion-cloud-deploy-2026-11-29/README.md)
has the apply and the observed cloud state. This ends the team-state/IAM blocker
for the API stack only. Hosted acceptance checks, the semantic gate, reranker
promotion and teammate acceptance are not recorded.

**November 21 MS4 local release follow-up:** [Discussion Live](architecture/discussion-verification-flow.md)
now matches the existing UI and has a real editable example. Its bounded local
preview enables Jev/per-source verification, ERE and three Vertex report roles.
[Current evidence](milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/README.md)
records five actual jobs with 15/15 completed roles, separate review, residual
wording/extraction limits and 90.0468% backend coverage. All historical attempts are
preserved; no general or held-out quality claim is made. The
[integration checklist](milestones/ms4/documents/DISCUSSION_LIVE_INTEGRATION_PLAN.md#16-implementation-checklist-and-acceptance-gates)
and [cloud handoff](../infra/runbooks/discussion-cloud-handoff.md) distinguish
published artifacts from the hosted deployment blocked by team-state/IAM access.
Discussion · Demo remains. No new hosted release or teammate acceptance is recorded.

**November 16 MS4 planning:** Harel requested the [full implementation plan](milestones/ms4/documents/PLAN_MS4.md)
after the [three requirement batches](milestones/ms4/documents/MS4_NOTES.md). Its work-package
table is the proposed MS4 work map; execution status remains PLANNED until actual
work and evidence are recorded. The dated MS3 board and acceptance gaps below are
preserved. This entry does not record new implementation, team sign-off or submission.

**November 12 documentation reconciliation:** the
[November 11 cloud evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records deployed API/RAG/ERE, Chroma VM/ingestion, Firebase sign-in/Hosting, a live
factual API result, correlated logs and a successful Vertex ERE bundle pipeline.
This supersedes earlier cloud-not-yet-implemented statements below. Cloud MiniLM
is off; held-out ERE forecasting, dashboards/alerts, independent recovery and an
end-to-end cloud ERE diagnostic remain open.
This reconciliation adds no new cloud run, acceptance or submission.

**November 12 reranker training:** Pam's [training record](milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md)
documents Vertex AI pipeline job `3861054446666514432`: six MiniLM reranker training
runs (CPU and NVIDIA T4) tracked in W&B, plus a compare step. It is an experiment in
`experiments/pam/reranker-vertex-ai`; the weights are not deployed and the cloud
reranker stays off.

**November 6 ERE integration:** the [stage 1 record](milestones/ms3/evidence/ere-stage1-2026-11-06/README.md)
freezes seven FRED histories and reproduces Martin's notebook; the
[stage 2 record](milestones/ms3/evidence/ere-stage2-2026-11-06/README.md) packages the
internal report service. The [stage 3 record](milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
documents optional application attachment and Statistical context UI under
contract 0.10.0. Exact compatible passed gates receive an in-sample selection
diagnostic; causal inference remains unassessed. Held-out forecasting, intervals,
cloud execution and artifact publication were still open at that local handoff.
Later cloud execution is recorded above; teammate approval and independent
artifact recovery are not inferred from publication.

**Publication/review handoff:** Harel requested publication of the integrated pilot
and updated documentation to main, with a detailed commit message. The
[Martin review file](milestones/ms3/ERE_MARTIN_REVIEW.md) records the review scope;
Martin's acceptance is pending. Git publication, shared Sites publication, cloud
release and remote artifact recovery remain separate operations.

The [follow-up integration review](milestones/ms3/evidence/argument-integration-review-2026-11-04/README.md) records the documentation, Docker,
regression/live checks and release review requested after the first integration.


**November 4 implementation update:** Jev argument extraction, per-claim FRED
verification, relationship factual gates and the single-person UI are implemented
locally. The old runtime grounder is retired. See the
[validation record](milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md).
Evaluated ERE forecasting, fresh independent acceptance evaluation and cloud release
were open at that checkpoint; later cloud evidence is linked above. Neither record
marks MS3 complete or implies teammate approval.


**Updated November 12, 2026.** This is the current execution record. The
[MS3 plan](milestones/ms3/PLAN_ms3_v2.md) defines proposed scope and acceptance;
[architecture](architecture/current-technical-architecture.md) describes current code.
No MS3 training, cloud deployment or application implementation is recorded as
completed merely because the plan or this board exists.

The original October 4 starter board and later MS2 updates are preserved
[in the prior tracker](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/PROJECT_TRACKER.md).
That record retains MS2-001–MS2-031, G0–G6, EXP-001–EXP-004, decisions, original
statuses and unconfirmed reviews. It is history, not the active task board below.

<a id="dashboard"></a>
## 1. Current baseline

| Field | Evidence-backed record |
|---|---|
| Repository | [harelgabainew/AC215_3_Continents](https://github.com/harelgabainew/AC215_3_Continents); local project `the-antagonist` |
| Current phase | Jev factual workflow and optional ERE context implemented; cloud deployment/bundle pipeline and W&B-tracked Vertex MiniLM training recorded; evaluated forecasting and generated explanation remain open |
| Planning baseline | `c0897de` published the integration plan; subsequent implementation evidence is linked above |
| Live product in code | One person’s argument; Jev extraction/typed grounding, independent FRED verification, evidence selection, factual gates and optional exact-profile ERE context |
| Retrieval/model | 1,000-series metadata catalog and chunked Chroma index; guarded MiniLM active locally with restored weights, off in the recorded cloud deployment |
| Contract | 0.10.0; [canonical contract guide](../packages/contracts/README.md) |
| Local runtime | Chroma → one-off ingestion → RAG → API → web, optional internal ERE; component locks and tests exist |
| Cloud runtime | Cloud Run API/RAG/ERE, Chroma VM, ingestion job, Firebase auth/Hosting, GCS ERE bundle and succeeded Vertex snapshot/selection/validation pipeline; [dated evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md) |
| MS3 gaps | Independent extraction acceptance, broader ERE coverage, held-out forecasting/uncertainty, generated explanation, cloud reranker, operational/recovery acceptance and cloud ERE request |
| Work allocation | Pam: cloud; Harel/Martin: shared remaining implementation; task leads/reviewers recorded as work begins |
| MS3 plan audit | Finished by Harel, the sole plan audit reviewer. No Martin/Pam audit or team-discussion dependency remains; engineering reviews and decisions are separate |
| Independent acceptance/submission | Only claims supported by specific records count. This tracker does not establish a Canvas receipt or unrecorded teammate approval |

The [root README](../README.md#testing-and-evaluation) preserves dated software/live
checks, including October 20 provider failures. Those measurements were not rerun
during the November 4 documentation pass.

<a id="maintenance"></a>
## 2. How to maintain status

| Status | Meaning |
|---|---|
| `PLANNED` | Scope described; implementation or reliable progress evidence not recorded |
| `READY` | Task boundary, dependencies and acceptance are sufficiently settled to start |
| `IN_PROGRESS` | Active work with a dated update and concrete next step |
| `BLOCKED` | Observed blocker, affected work and resolution owner identified |
| `IN_REVIEW` | Deliverable and evidence available for review; review outcome not invented |
| `DONE` | Acceptance evidence and the required reviewer outcome recorded |
| `DEFERRED` | Explicitly outside the current delivery scope |

Each active task records a lead/reviewer, dependency, code or run reference, latest
meaningful update, acceptance evidence and next action. Harel coordinates the view;
all owners keep their records accurate. Evidence of implementation, test execution,
review, agreement and submission are distinct. Harel's MS3 plan audit is already
finished; task reviewers and engineering gates below do not reopen that audit or
require audits from Martin or Pam. Pure documentation work needs link, source
and diff checks, not fictitious application test runs.

<a id="decisions"></a>
## 3. Decisions and unresolved questions

The [decision index](decisions/README.md) preserves earlier ADR identities and
supersessions. Do not close their historical participant confirmations automatically.
The active MS3 decisions are:

| Decision | Current record | Next evidence |
|---|---|---|
| Required product path | Harel's direction: extraction → independent subclaim checks → inference/ERE evidence → faithful explanation | Implemented contract/examples and acceptance results |
| Extractor/provider | Jev 1.14.0; selected refined extraction and targeted typed grounding promoted into production | Fresh independent semantic/latency acceptance |
| ERE task/model | Monthly CPI-growth → unemployment level selection pilot; forecasting target/horizon/evaluation remain open | [Method decision record](milestones/ms3/ere-method-decision.md) |
| Coverage | Catalog-wide eligibility workflow, separately declared validated artifacts/reports | Metadata/history/artifact coverage counts |
| Engineering delivery | Cloud services, auth, ERE workflow and correlated logging have [run evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md); W&B-tracked Vertex MiniLM training has a [training record](milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md); dashboards/alerts are absent | Trained cloud reranker, training identity, rollback/recovery and end-to-end ERE access |
| Ownership | Pam cloud; Harel/Martin shared remainder | Task-level lead/reviewer and concrete handoff |
| Demonstration | One actual argument request through required layers, exact example still open | Integrated result and matching request logs |
| Optional work | Debate agents optional; OCR/additional providers/persistent profiles and discussion history remain outside the proposed minimum; Firebase sign-in is implemented | Explicit later scope decision |

The course requirements and Javier's written short-note/API-demonstration feedback
are distinguished from Harel's broader product choices in the
[plan](milestones/ms3/PLAN_ms3_v2.md#3-course-engineering-obligations-and-technical-ta-feedback).

<a id="task-board"></a>
## 4. MS3 task board

Task letters match the plan's work packages. Shared ownership is recorded below;
individual leads/reviewers have not been invented. Implemented slices remain
`IN_REVIEW` until their remaining independent acceptance is recorded.

| ID | Work | Owner | Dependency | Status | Evidence / next action |
|---|---|---|---|---|---|
| PRE-MS3-DATA-CLOUD | Publish current DVC candidates and verify independent GCS recovery | Pam, assigned by Harel Nov 4 | Local tooling, prepared versions and local recovery evidence | PLANNED | [Concrete handoff](team/PAM.md#data-versioning-handoff); cloud work explicitly deferred to Pam, no new main pointers published yet |
| MS3-DOC | Align current guides, historical pointers and agent onboarding | Harel-directed documentation pass | Approved file-by-file review | IN_REVIEW | Nov 4: source review, 1,067 local links/anchors, protected-record hashes and documentation-only diff checks passed. This documentation review status is separate from the finished plan audit |
| MS3-A | Scope, rules, contracts and method decisions | Harel + Martin; Pam checks cloud constraints | Current baseline and audit | PLANNED | Freeze supported shapes and research/evaluation choices |
| MS3-B | Extraction and synthetic argument evaluation | Harel + Martin | A argument interface | IN_REVIEW | Jev production extraction, recorded regressions and selected live checks exist; independent labels/acceptance remain open |
| MS3-C | Multi-claim grounding and verification | Harel + Martin | A, B interface | IN_REVIEW | Shared context/IDs, typed grounding, partial failures and live FRED calculations validated; user/independent review remains open |
| MS3-D | Histories, eligibility, transforms and splits | Harel + Martin | A research gate | IN_PROGRESS | Seven-series frozen pilot and monthly guards; Nov 11 evidence records Vertex snapshot execution/GCS bundle publication. Independent recovery, broader profiles and evaluation splits remain open |
| MS3-E | ERE training, evaluation and artifact export | Harel + Martin | D | IN_PROGRESS | Notebook-parity selection report and cloud-published serving bundle exist; no held-out comparison or interval evaluation. The Vertex selection pipeline is not MiniLM training |
| MS3-F | Cloud workflow and model service | Pam; Harel/Martin supply model/service code | Early interface smoke; E for release | IN_PROGRESS | Nov 11: [cloud deployment evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md) records the `dev` deployment, live API calls behind Firebase sign-in, Cloud Logging trace and succeeded ERE Vertex AI pipeline run. Allowlist expanded to seven accounts including the course TA (revision `antagonist-api-00009-4l7`). Nov 12: [reranker training record](milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md) adds W&B tracking and Vertex AI training job `3861054446666514432` (6 runs, CPU and T4). Open: MiniLM reranker off in cloud, dashboards/alerts, rollback procedure |
| MS3-G | API/link/evidence integration | Harel + Martin | C, E/F interface | IN_PROGRESS | Contract 0.10, passed-gate ERE adapter and separate statistical evidence implemented; causal relationship remains unassessed |
| MS3-H | Explanation and live argument UI | Harel + Martin | A fixtures, then C/G integration | IN_PROGRESS | Parent/subclaim UI, selected evidence and error states implemented; generated explanation remains open |
| MS3-I | Integrated validation and reproduction | All, by component | B–H | IN_PROGRESS | Local regression/browser/live-provider checks and Nov 11 cloud factual/auth/log checks recorded; second-person reproduction and cloud ERE request remain open |
| MS3-STRETCH | Supporting/Challenging/Judge agents | Unassigned | Required delivery accepted and time available | DEFERRED | No promised implementation or vendor choice |

<a id="checkpoints"></a>
## 5. Checkpoints

The [plan schedule](milestones/ms3/PLAN_ms3_v2.md#13-schedule-from-the-current-state)
contains November 4–12 targets. A calendar date is not completion evidence. Record
actual progress before changing a state; re-estimate missed gates rather than
marking them passed. The official deadline is November 12 at 10 PM ET.

| Gate | Current state | Required evidence |
|---|---|---|
| Documentation/source alignment | IN_REVIEW | Current guides checked against code; local links, protected records and Markdown-only scope verified. No additional individual plan audits are required |
| Provider/method/contracts | PARTIAL EVIDENCE | Jev and contract 0.10.0 implemented; forecasting/evaluation decision record and independent acceptance remain open |
| Local argument and cloud candidate | PARTIAL EVIDENCE | Local argument/ERE integration and Nov 11 factual cloud request/pipeline recorded; no cloud ERE diagnostic request |
| Evaluated release/integration | NOT RECORDED | Diagnostic bundle is deployed, but no held-out forecast/report approval or complete integrated acceptance |
| Reproduction and access | PARTIAL EVIDENCE | Allowlisted sign-in, API calls and image/run IDs recorded; independent recovery, staff invocation and source build commit remain unrecorded |

<a id="integration"></a>
## 6. Artifact and handoff register

Use [data/model cards](research/README.md), [contracts](../packages/contracts/README.md)
and [restore instructions](../infra/runbooks/restore.md) for the authoritative
versions and access procedures. Avoid a second copied version table that drifts.

| Component | Current record | MS3 boundary |
|---|---|---|
| Metadata catalog/index | Pinned catalog, versioned complete chunks and DVC index snapshot | Not an ERE numerical-history dataset |
| Reranker | `cross-encoder-16cd8f0835fdc919`, restored/exported immutable bundle | Existing trained relevance model, not an ERE predictor |
| Rule/verifier policies | Executable source and reviewed configs | Historical calculations remain authoritative |
| ERE snapshot/model/report | Seven-series pilot, frozen selection bundle and read-only report service; Vertex-generated GCS bundle loaded in cloud ERE | [Local reproduction](milestones/ms3/evidence/ere-stage1-2026-11-06/README.md) and [cloud run/bundle identities](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md); independent recovery and held-out evaluation remain open |
| Cloud service/workflow | Pulumi services/auth/Hosting and successful Vertex ERE pipeline; API/RAG request trace and live factual verdict recorded | [Nov 11 evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md) and [Nov 12 training record](milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md); no cloud MiniLM inference or cloud ERE request |

Harel/Martin hand Pam locked code/images, dataset/config manifests, artifact contracts,
resource expectations, a small smoke input and failure behavior. Pam returns actual
remote commands, immutable outputs, endpoint authentication and log access. Existing
local images or GCS index storage alone do not establish this cloud workflow.

<a id="experiments"></a>
## 7. Data and experiment records

- [Existing research](research/README.md) separates reranking scores, complete
  application regression results and historical failed approaches.
- The 30-case grounding development set and 174 team-authored golden claims are
  existing development/regression data. They are not independent MS3 argument labels
  or ERE forecasting targets.
- Argument cases and recordings are in `golden_dataset/arguments/` and
  `tests/fixtures/jev/`, with experiment provenance. They are development/regression
  material. Fresh independently reviewed acceptance cases and ERE snapshots/reports
  still need separate family/time boundaries and versions.
- The [annotation protocol](research/annotation-protocol.md) guides review; its
  existence does not establish that annotation or independent evaluation occurred.

<a id="risks"></a>
## 8. Current risks and blockers

No implementation blocker is asserted solely from a planned risk. Record observed
failures separately with dates and affected work.

| Risk | Owner / response |
|---|---|
| Provider emits valid structure but changes meaning | Harel/Martin: semantic cases, source fidelity and explicit unresolved fields |
| ERE scope stays too broad for remaining time | Harel/Martin: bounded method/cohort decision before full training |
| Histories/targets leak future information or revisions | Harel/Martin: explicit cutoffs, chronological splits and revised-data limits |
| Cloud packaging/auth blocks integration late | Pam with Harel/Martin: early small interface smoke |
| Old docs are mistaken for current authority | Documentation pass: maintained entrypoints and historical pointers |
| Unsupported inference is presented as causal proof | All: distinct premise, predictive and inference outputs |
| Provider availability changes | Preserve recorded limitations; operational failures remain separate from verdicts |

<a id="updates"></a>
## 9. Updates and meetings

Record: **date/person → changed deliverable → commit/run/evidence → consumer →
remaining blocker → next action/owner**. For a decision, add participants, alternatives,
rationale, unresolved disagreement and resulting change. Use
[dated meeting records](meetings/README.md) for actual meetings.

Harel has completed the sole MS3 plan audit. The
[audit team-discussion file](milestones/ms3/audit/team-discussion.md) is optional
for a discussion the team chooses to hold; it is not a prerequisite for proceeding.
Record actual engineering decisions and disagreements in the relevant task or
method decision record. Do not infer a meeting or team agreement from the completed
audit, plan or this board.

<a id="future"></a>
## 10. Deferred and future work

The [future architecture notes](architecture/README.md) retain FUT-001–FUT-008.
Required argument extraction and cloud ERE bundle workflow are implemented; ERE
uncertainty remains open; W&B/Vertex MiniLM training has a recorded experiment run. Full debate, additional providers, OCR,
persistent profiles/discussion/moderation, broad causal identification and automatic retraining remain
outside the proposed minimum. Revisit scope with actual evidence and a named owner.

<a id="submission"></a>
## 11. Historical submissions and change record

Preserve submitted branches, evidence and the exact recorded hash/receipt. The
current main branch, a successful push, a model artifact and a service revision
are different identities. This documentation pass does not invent a missing MS2
submission or teammate acceptance record. Original MS2 submission fields remain
[in the historical tracker](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/PROJECT_TRACKER.md#submission).

| Date | Change | Evidence/limit |
|---|---|---|
| Nov 12, 2026 | Pam recorded MiniLM reranker training on Vertex AI with W&B tracking (job `3861054446666514432`) and added the MS3 deliverables section to the root README | [Training record](milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md); experiment only, weights not deployed, metrics on development rows |
| Nov 12, 2026 | Current Markdown reconciled with merged deployment/auth/pipeline code and Nov 11 evidence | Documentation-only; no new runtime measurement, acceptance, build-source hash or submission receipt |
| Nov 11, 2026 | Pam recorded cloud deployment, sign-in, real API verdict, request logs and succeeded Vertex ERE pipeline | [Cloud evidence](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md); cloud reranker off, ERE request and advanced training not demonstrated |
| Nov 4, 2026 | Harel finished the individual audit and requested a detailed new MS3 plan | [Audit](milestones/ms3/audit/audit-harel.md); later sole-reviewer clarification recorded below |
| Nov 4, 2026 | New plan published alone to main | [f1ca95c](https://github.com/harelgabainew/AC215_3_Continents/commit/f1ca95c980204439a7258d7d0b641edbd41e0105); no application implementation |
| Nov 4, 2026 | Documentation alignment authorized after a repository-wide review | Source/link/diff and protected-record checks passed; no new runtime/model results or inferred team approval |
| Nov 4, 2026 | Harel confirmed he is the sole MS3 plan audit reviewer and that his audit is Finished | No Martin/Pam audit or team-discussion prerequisite remains. Implementation ownership, code reviews and engineering decision gates are unchanged; no team agreement is fabricated |
