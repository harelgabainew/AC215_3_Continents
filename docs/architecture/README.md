# Architecture guides

**November 21 current status:** [MS4 completed work, original-plan gaps and teammate deployment request](../milestones/ms4/STATUS_MS4.md).
Discussion Live is published with passing CI; ERE research, independent evaluation,
production monitoring, cloud validation and submission work remain partial/open.
This does not change existing team assignments or the finished MS3 audit.

The current local application uses Jev argument extraction, typed per-claim
compilation, independent FRED calculations and relationship factual gates, under
contract **0.10.0**. Passed gates can receive optional ERE in-sample statistical
context, fitted on demand for the grounded premise and conclusion series. Relationship validity
and causation remain unassessed. RAG retains the trained cross-encoder and separate
Chroma server. Cloud services, Firebase sign-in/Hosting and the since-removed
Vertex ERE bundle pipeline have [November 11 evidence](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md).
That cloud RAG revision disables MiniLM. Held-out ERE forecasting, W&B tracking
and Vertex MiniLM training remain unfinished.

The November 21 local implementation adds a separate opt-in Discussion Live
workflow under `discussion-1.0`, with durable jobs and source-owned nested
argument results. Generated reports, hosted execution and operational acceptance
have separate [release gates](../milestones/ms4/DISCUSSION_LIVE_INTEGRATION_PLAN.md).

| Guide | What it explains |
|---|---|
| [Current technical architecture](current-technical-architecture.md) | Active components and implementation boundaries |
| [Argument verification](argument-verification-flow.md) | Request stages, context, individual results, factual gates, UI and failure behavior |
| [Discussion verification](discussion-verification-flow.md) | Attributed input, checkpointed stages, frozen evidence, separate cases/arbiter and partial results |
| [Claim-flow entrypoint](claim-verification-flow.md) | Current flow and preserved MS2 walkthrough |
| [Local runtime](ms2-runtime.md) | Compose topology retained from MS2 and current operation |
| [Cloud delivery](future/FUT-006-deployment-cicd.md) | Implemented stacks/workflow, recorded deployment and remaining operational gates |
| [Contracts](contracts.md) | Current schema and coordinated producer/consumer changes |
| [Compatibility](compatibility-envelope.md) | Version checks and evidence provenance |

Use the [root README](../../README.md) for setup and the
[ERE application integration record](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
for validation scope and remaining limits. Earlier
[argument integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md),
[MS2 architecture](ms2-technical-architecture.md),
[MS2 verification](ms2-claim-verification-flow.md), reranker reports and previous
frontend releases remain dated records of their original versions.

## Remaining MS3 architecture

The [MS3 plan](../milestones/ms3/PLAN_ms3_v2.md) and
[integration plan](../milestones/ms3/JEV_INTEGRATION_PLAN.md) distinguish delivered
argument extraction/verification and optional statistical context from remaining inference assessment, ERE
forecasting/predictive-information evidence, generated explanation and cloud
training requirements and operational acceptance. Harel’s sole plan audit is finished. Independent extraction
acceptance and engineering decisions remain separate; debate agents are optional.
The [ERE integration plan](../milestones/ms3/ERE_INTEGRATION_PLAN.md) records the
staged offline-report, service and application work.

The [guide](../PROJECT_GUIDE.md#architecture), [SRS](../SRS.md#scope) and
[tracker](../PROJECT_TRACKER.md) record status. [Future records](future/) retain
FUT-001–FUT-008 identities. Placeholders in `services/agents/` and API
`multimodal/` remain inert. Single claim retains its multi-claim argument flow;
Discussion Live is separate from preserved Discussion and Screenshot demos.
