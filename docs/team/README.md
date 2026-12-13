# Team responsibilities and handoffs

Use the [release evidence](../milestones/ms5/README.md) for operational status. The latest allocation recorded here comes from the November 12 reconciliation requested by Harel. It does not establish individual sign-off, a new assignment or a completed review.

| Teammate | MS3 responsibility | Main handoff |
|---|---|---|
| **Pam** | Cloud training execution, pipeline/deployment configuration, identities/access, artifact hosting, operational monitoring and rollback | Runnable cloud workflow, model endpoint, versions, invocation and log access |
| **Harel and Martin, shared** | Argument extraction/grounding, deterministic integration, ERE research/data/model/evaluation, contracts, explanation, frontend and application tests | Locked executable code, validated inputs/outputs, artifacts, tests and documentation for cloud integration |
| **All** | Shared interfaces, review, operational understanding and recorded scope decisions | One teammate can use and explain another workstream's output |

Keep a lead and reviewer for each work package. The [MS3 plan](../milestones/ms3/PLAN_ms3_v2.md#12-work-packages-and-concrete-acceptance) and its [task board](../PROJECT_TRACKER.md#task-board) preserve original dependencies.

Personal handoff history remains in [Harel](HAREL.md), [Martin](MARTIN.md) and
[Pam](PAM.md). [D01](../decisions/D01-api-verifier-ownership.md) records the original
MS2 API/verifier proposal, not a new exclusive assignment for MS3.

[Martin's ERE handoff](../milestones/ms3/ERE_MARTIN_REVIEW.md) records the review questions separately from implementation.

## What everyone should understand

Trace one input through [Claim](../architecture/claim-verification-flow.md) or [Discussion](../architecture/discussion-verification-flow.md). Identify which steps call providers, which compute a value from FRED and which explain the evidence. Explain what a user sees if a step abstains, a worker retries or the optional ERE service is unavailable.

Use the [deployment diagram](../architecture/system-overview.md) to trace a hosted request from Firebase through the GKE gateway. Check [startup](../../infra/runbooks/startup.md) for differences between recorded fixtures and live services.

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
