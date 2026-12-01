# Team responsibilities and handoffs

**November 21 current status:** [MS4 completed work, original-plan gaps and teammate deployment request](../milestones/ms4/documents/STATUS_MS4.md).
Discussion Live is published with passing CI; ERE research, independent evaluation,
production monitoring, cloud validation and submission work remain partial/open.
This does not change existing team assignments or the finished MS3 audit.

**Current working allocation · reconciled November 12, 2026.** Harel requested the MS3 plan
and documentation alignment. This allocation records that direction; it does not
invent Pam's or Martin's individual sign-off or availability.

| Teammate | MS3 responsibility | Main handoff |
|---|---|---|
| **Pam** | Cloud training execution, pipeline/deployment configuration, identities/access, artifact hosting, operational monitoring and rollback | Runnable cloud workflow, model endpoint, versions, invocation and log access |
| **Harel and Martin, shared** | Argument extraction/grounding, deterministic integration, ERE research/data/model/evaluation, contracts, explanation, frontend and application tests | Locked executable code, validated inputs/outputs, artifacts, tests and documentation for cloud integration |
| **All** | Shared interfaces, review, operational understanding and recorded scope decisions | One teammate can use and explain another workstream's output |

Choose a lead and reviewer for each work package as work begins; shared ownership
is not an instruction for both people to edit the same file simultaneously. The
[plan](../milestones/ms3/PLAN_ms3_v2.md#12-work-packages-and-concrete-acceptance) defines
work packages and dependencies; the [tracker](../PROJECT_TRACKER.md#task-board)
records actual progress. Do not infer current assignments from old MS2 TODO labels.

Personal handoff history remains in [Harel](HAREL.md), [Martin](MARTIN.md) and
[Pam](PAM.md). [D01](../decisions/D01-api-verifier-ownership.md) records the original
MS2 API/verifier proposal, not a new exclusive assignment for MS3.

Martin's current [ERE integration review handoff](../milestones/ms3/ERE_MARTIN_REVIEW.md)
documents the notebook-to-application changes and exact review questions.
Review is pending; the completed integration does not imply teammate acceptance.

## What everyone should understand

The implemented path is browser → analysis API → Jev argument extraction →
per-claim metadata retrieval/reranking → Jev selections and typed compilation →
exact FRED observations → independent deterministic verification → factual gates
and selected evidence display. Chroma is a separate server in Compose. MiniLM
ranks candidates; it does not determine truth. Discussion/screenshot inputs are
currently demos. Exact compatible passed gates can receive the optional frozen
ERE diagnostic as Statistical context; it establishes no causal relationship.
The [November 11 record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
documents cloud services, Firebase sign-in/Hosting, live factual API checks,
correlated logging and the successful Vertex ERE bundle pipeline. Cloud RAG
disables MiniLM; local active-reranker evidence is not cloud inference evidence.
Held-out forecasting, generated explanation, W&B/Vertex MiniLM training and
independent operational/recovery acceptance remain open.

Use the [architecture](../architecture/current-technical-architecture.md),
[verification flow](../architecture/claim-verification-flow.md),
[contracts](../../packages/contracts/README.md) and [startup runbook](../../infra/runbooks/startup.md).
The active plan explains the separate MS3 extension; historical model language in
older notes is not the current runtime inventory.

## Work boundaries

- Shared domain/request/response definitions belong in `packages/contracts`; change
  the producer, schema exports, generated frontend types and runtime checks together.
- Production code must not import `experiments/` or golden answer specifications.
  Personal sandboxes retain their authorship; reusable implementation moves through
  the appropriate component and tests.
- Environments are per project. There is no root `pyproject.toml` installation.
  See [environment setup](../engineering/environment-setup.md) for locks and commands.
- Pam owns cloud configuration/execution; Harel/Martin supply the model/application
  entrypoints, artifact contracts and resource expectations. Diagnose that interface
  early with a small smoke, then distinguish real fitting and release evidence.
- Current observation fetching remains bounded and on demand. The local ERE pilot
  freezes seven histories separately; metadata retrieval is not a history store.
- Preserve original results and distinguish completed implementation from unrecorded
  review, independent reproduction or submission.

## Review and decisions

For each handoff, record what another person can now run, the code/data/artifact
identity, validation and limitations, remaining questions and next owner. Use the
[tracker templates](../PROJECT_TRACKER.md#updates). Consult the
[decision index](../decisions/README.md) for actual records rather than a copied count.

Harel is the sole MS3 plan audit reviewer, and his
[audit is Finished](../milestones/ms3/audit/audit-harel.md). Its observations
inform the current plan. No audit from Martin or Pam, or team-discussion record,
is required to complete this plan review or proceed with the planned work.

Code reviews, interface handoffs, model/evaluation decisions and release gates
remain separate engineering responsibilities. Record their actual evidence and
participants as work proceeds. The [team-discussion record](../milestones/ms3/audit/team-discussion.md)
is optional for a discussion the team chooses to hold; Harel's completed plan
audit does not imply that such a discussion or team agreement occurred.

## Historical MS2 allocation

Harel's repository/model/frontend work, Martin's data/RAG work and Pam's local
runtime work are historical contributions. The complete earlier team map—including
original assignments, pending confirmations and MS2-only instructions—is preserved
[in its prior version](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/team/README.md).
Its TODO-based file search and instruction to ignore MS3 are not current onboarding.
