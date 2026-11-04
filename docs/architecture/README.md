# Architecture guides

These guides describe the implemented application inspected on November 4, 2026:
contract 0.8.0, reviewed compositional verification, active candidate reranking,
and a separate Chroma server in Compose. Source inspection is separate from the
dated test and live-run evidence linked in each guide.

| Guide | What it explains |
|---|---|
| [Current technical architecture](current-technical-architecture.md) | Components, storage, models, containers, interfaces, compatibility and implemented limits |
| [Whole pipeline logic and flow](claim-verification-flow.md) | Preparation, request decisions, a recorded numerical example, outcomes and model training |
| [Runtime](ms2-runtime.md) | Local containers, dependency order and operation |
| [Contracts](contracts.md) | Current schema and coordinated producer/consumer changes |
| [Compatibility](compatibility-envelope.md) | Version checks and evidence provenance |

Use the [root README](../../README.md) for setup and the
[golden integration report](../../golden_dataset/integration-report-2026-10-18.md)
for the compositional-grounding handoff. The [active reranker report](../milestones/ms2/reranker-active.md)
records model deployment; the [frontend release](../milestones/ms2/frontend-integration-2026-10-17.md)
records the canonical interface. Earlier evidence remains dated evidence.

## Proposed MS3 architecture

The [November 4 MS3 plan](../milestones/ms3/PLAN_ms3_v2.md) proposes required
argument extraction, independent subclaim verification, bounded inference
assessment, ERE forecasting/predictive-information evidence, faithful explanation,
and cloud training/serving. Harel is the sole plan audit reviewer and has finished
his audit. The plan records his requested direction; it remains a draft with open
method decisions, not completed code. Debate agents remain optional.

The [project guide](../PROJECT_GUIDE.md#architecture), [SRS](../SRS.md#scope), and
[tracker](../PROJECT_TRACKER.md) distinguish that proposal from current behavior.
The [future records](future/) retain FUT-001–FUT-008 identifiers.

Comment-only placeholders remain inert in `services/agents/`,
`services/api/src/antagonist_api/discussion/`, and
`services/api/src/antagonist_api/multimodal/`. The frontend has live single-claim
review, an evidence map and Perspectives navigation; discussion/screenshots are
explicit demos. A screen or directory does not establish backend implementation.
