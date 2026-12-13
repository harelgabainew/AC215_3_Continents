# Architecture guides

Start with the [system diagrams](system-overview.md) for a deployment map and an end-to-end sequence. The [technical architecture](current-technical-architecture.md) explains ownership, trust boundaries and failure handling.

| Question | Authoritative guide |
| --- | --- |
| What does a user see? | [Claim](claim-verification-flow.md) · [Discussion](discussion-verification-flow.md) |
| How does a statement become a calculation? | [Shared argument verifier](argument-verification-flow.md) |
| How does the user clarify an ambiguous result? | [Claim sessions](claim-preparation-flow.md) · [Discussion recovery](discussion-preparation-flow.md) |
| Which payloads can be stored and reopened? | [Interface map](contracts.md) · [Contract source and regeneration](../../packages/contracts/README.md) |
| Where do the agents run? | [Report roles](../../services/agents/README.md) · [Job execution](../../services/api/src/antagonist_api/jobs/README.md) |
| How are changes released? | [Infrastructure](../../infra/README.md) · [Release gates](../../infra/runbooks/ms5-release-automation.md) |

## Remaining MS3 architecture

For design history, see the [original verification flow](ms2-claim-verification-flow.md), [runtime](ms2-runtime.md), [technical design](ms2-technical-architecture.md) and [reviewed MS3 plan](../milestones/ms3/PLAN_ms3_v2.md). Documents in [future](future/) record proposals at the time of writing. Check the current component before treating any proposal as implemented.
