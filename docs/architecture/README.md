# Architecture guides

The current local application uses Jev argument extraction, typed per-claim
compilation, independent FRED calculations and relationship factual gates, under
contract **0.9.0**. RAG retains the trained cross-encoder and separate Chroma server.
ERE relationship assessment and cloud training/serving remain unimplemented.

| Guide | What it explains |
|---|---|
| [Current technical architecture](current-technical-architecture.md) | Active components and implementation boundaries |
| [Argument verification](argument-verification-flow.md) | Request stages, context, individual results, factual gates, UI and failure behavior |
| [Claim-flow entrypoint](claim-verification-flow.md) | Current flow and preserved MS2 walkthrough |
| [Local runtime](ms2-runtime.md) | Compose topology retained from MS2 and current operation |
| [Contracts](contracts.md) | Current schema and coordinated producer/consumer changes |
| [Compatibility](compatibility-envelope.md) | Version checks and evidence provenance |

Use the [root README](../../README.md) for setup and the
[argument integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md)
for actual local validation. [MS2 architecture](ms2-technical-architecture.md),
[MS2 verification](ms2-claim-verification-flow.md), reranker reports and previous
frontend releases remain dated records of their original versions.

## Remaining MS3 architecture

The [MS3 plan](../milestones/ms3/PLAN_ms3_v2.md) and
[integration plan](../milestones/ms3/JEV_INTEGRATION_PLAN.md) distinguish delivered
argument extraction/verification from remaining inference assessment, ERE
forecasting/predictive-information evidence, generated explanation and cloud
training/serving. Harel’s sole plan audit is finished. Independent extraction
acceptance and engineering decisions remain separate; debate agents are optional.

The [guide](../PROJECT_GUIDE.md#architecture), [SRS](../SRS.md#scope) and
[tracker](../PROJECT_TRACKER.md) record status. [Future records](future/) retain
FUT-001–FUT-008 identities. Placeholders in `services/agents/`, API `discussion/`
and `multimodal/` remain inert. The implemented multi-claim argument belongs to
Single claim mode; discussion and screenshot inputs remain explicit demos.
