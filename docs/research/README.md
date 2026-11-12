# Research records

Maintained navigation reconciled November 12, 2026. Original MS2 workstreams were
Harel (model/evaluation) and Martin (data); the [MS3 draft](../milestones/ms3/PLAN_ms3_v2.md)
proposes shared Harel/Martin research and application work, with Pam leading cloud.

- [Model card](model-card.md): active MiniLM, its boundaries and retired classifiers.
- [Evaluation report](evaluation-report.md): chronological recorded results and limitations.
- [Data card](data-card.md): catalog, datasets, stored evidence and index recovery.
- [Annotation protocol](annotation-protocol.md): proposed review/split procedure; execution remains separate.

The [October 18 integrated golden evaluation](../../golden_dataset/integration-report-2026-10-18.md)
follows an earlier 1/174 baseline. The [October 20 command check](../../README.md#latest-command-check-october-20-2026)
records later provider failures. These are dated, reused development-set results,
not fresh measurements or an untouched natural-claim benchmark.

The [A/B/C/D experiment](../../experiments/harel/semantic-grounding-2026-10/README.md)
contains methods and failure analysis. Only A has an active candidate-ordering
integration; B/C/D remain experimental. [Runtime validation](../milestones/ms2/reranker-active.md)
and model-quality evaluation answer different questions.

The [November 11 cloud evidence](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records services, access, a factual API request and a successful Vertex ERE bundle
pipeline, not a held-out evaluation. Cloud RAG disables MiniLM.
The later [Vertex/W&B reranker experiment](../../experiments/pam/reranker-vertex-ai/README.md)
records six completed training runs, screenshots and results. Its checkpoints
remain experimental; cloud ERE invocation is separate from those training runs.

Jev development experiments and production regression/live checks are linked in
[Harel’s experiments](../../experiments/harel/README.md) and the
[integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md).
They do not establish a fresh independent extraction acceptance score.
Martin's monthly predictor-selection method now has a
[frozen-data reproduction](../milestones/ms3/evidence/ere-stage1-2026-11-06/README.md),
[internal report service](../milestones/ms3/evidence/ere-stage2-2026-11-06/README.md)
and [application/UI integration](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md).
It is in-sample context for monthly CPI growth → unemployment level. Broader
[ERE method/evaluation work](../milestones/ms3/PLAN_ms3_v2.md#7-ere-research-resolve-methods-before-full-implementation)
remains proposed; no held-out forecast or causal accuracy score is claimed. Reports must retain origins,
counts and limitations; unmeasured values stay **unmeasured**.
