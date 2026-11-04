# Recorded evidence

This is an index of recorded MS2 evidence. Each capture retains its own date,
source revision, scope and limitations; it is not proof that a current deployment
was tested or that the MS3 proposal is implemented.

- [Harel October 19 deliverables](harel-2026-10-19/README.md): fresh live claim, retrieved metadata, calculation, logs, runtime status and frontend screenshots.
- [MS2 presentation](../presentation/README.md): editable deck, source outline, speaker notes and rehearsal plan.
- [October 18 golden integration](../../../../golden_dataset/integration-report-2026-10-18.md): dated whole-system result; older evidence below retains its original scope. See the [maintained evaluation guide](../../../../README.md#testing-and-evaluation) for later recorded checks and current commands.

[Chunked retrieval integration](chunked-retrieval-live.json) records the October 16 live index, all-series lookup checks, FRED calculation checks and shadow-model labels after PR #3 integration. It is an integration regression record, not a retrieval-quality benchmark.

- [reranker-active.json](reranker-active.json): October 18 classifier retirement, active ranking, source-separated metrics and before/after checks; see [release report](../reranker-active.md).
- `unrate-live.json`: original one-series run (historical contract v0.2).
- `fred-1000-live.json`: expanded real numerical checks through the web proxy.
- `grounding-before-alias-priority.json`: development failures found with 1,000 semantic candidates.
- `grounding-development.json`: development results after adding reviewed-name priority.
- `calculations-model-live.json`: percentage, year-over-year, annual-mean and selector checks before the verdict model was added.
- `series-selector-evaluation.json`: grouped synthetic selector evaluation.
- `series-selector-pipeline.json`: retrieval and full-pipeline comparison using recorded FRED evidence.
- `verdict-model-evaluation.json`: four-class verdict model's synthetic evaluation, split and source hashes.
- `verdict-model-live.json`: live checks covering all four shadow-model labels.
- `verdict-calculations-live.json`: extended calculation/abstention checks with the final verdict model.
- [reranker-shadow-live.json](reranker-shadow-live.json): trained cross-encoder artifact hashes, CPU ranking evaluation, unchanged live responses and shadow logs; see the [integration report](../reranker-shadow.md).

These are explicitly recorded test/demo artifacts, never live API fallbacks.
They contain no keys. Current metadata and generated examples contain no
numerical observations. Recorded response files do contain the dated observations
used for their checks. Synthetic scores are not independent human-evaluation
results. See [the expansion report](../fred-1000-expansion.md) and
[verdict report](../verdict-model.md).
