# Research and evaluation

Use the [data inventory](../data-inventory.md) to identify inputs, the [training guides](../../experiments/README.md) to reproduce a recipe and the [release evidence](../milestones/ms5/README.md) to verify model publication and serving.

## Interpreting the results

- **Retrieval.** The cross-encoder orders a small candidate set. Compare ordered results and fallback behavior using the [RAG guide](../../services/rag_api/README.md). A better rank cannot decide whether a numerical statement is true.
- **Discussion.** The [frozen acceptance candidate](../../golden_dataset/discussions/acceptance-v1/README.md) separates inputs, proposed labels and review records. Integrity and overlap checks cannot establish independent label quality.
- **Statistical context.** The [ERE guide](../../services/ere/README.md) distinguishes the original pilot, frozen reports and on-demand requests. Record the data window and selection procedure before interpreting a fit.

## Research records

- [Model card](model-card.md): active MiniLM, its boundaries and retired classifiers.
- [Evaluation report](evaluation-report.md): chronological recorded results and limitations.
- [Data card](data-card.md): catalog, datasets, stored evidence and index recovery.
- [Annotation protocol](annotation-protocol.md): proposed review/split procedure; execution remains separate.

The [October 18 integrated golden evaluation](../../golden_dataset/integration-report-2026-10-18.md)
follows an earlier 1/174 baseline. The [October 20 command check](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/README.md#historical-command-check-october-20-2026)
records later provider failures. These are dated, reused development-set results,
not fresh measurements or an untouched natural-claim benchmark.

The [A/B/C/D experiment](../../experiments/harel/semantic-grounding-2026-10/README.md)
contains methods and failure analysis. Only A has an active candidate-ordering
integration; B/C/D remain experimental. [Runtime validation](../milestones/ms2/reranker-active.md)
and model-quality evaluation answer different questions.

The [November cloud run](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md) captured a deployment with reranking disabled. The [current deployment](../../infra/README.md) uses active reranking. The two runs have different serving configurations.

Jev development experiments and production regression/live checks are linked in
[Harel’s experiments](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/README.md) and the
[integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md).
They do not establish a fresh independent extraction acceptance score.
Martin's monthly predictor-selection method now has a
[frozen-data reproduction](../milestones/ms3/evidence/ere-stage1-2026-11-06/README.md),
[internal report service](../milestones/ms3/evidence/ere-stage2-2026-11-06/README.md)
and [application/UI integration](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md).

The original pilot measured in-sample predictor selection. See the [method discussion](../milestones/ms3/PLAN_ms3_v2.md#7-ere-research-resolve-methods-before-full-implementation) for the additional work required to claim predictive performance.
