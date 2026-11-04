# Jev interpretation and reranker export

Harel and Martin share MS3 implementation; the existing experiment and its
recorded authorship remain unchanged. The only project-trained model used by the application is the
MiniLM cross-encoder, which runs in RAG. The frozen EmbeddingGemma encoder is
still required for retrieval; it was not trained by this project.

| Location | Responsibility |
|---|---|
| `src/antagonist_ml/inference/argument_extraction.py`, `argument_context.py` | Source spans, statement attributes, asserted links and inherited context |
| `src/antagonist_ml/inference/jev_grounding.py`, `jev_questions.py`, `grounding_compiler.py` | Sequential model selections and native typed compilation; no numerical truth decisions |
| `src/antagonist_ml/inference/check_periods.py` | Exact monthly, quarterly, reviewed annual/fiscal and daily/weekly observation requirements |
| `src/antagonist_ml/inference/time_resolution.py` | One reference clock, relative periods and frequency-aware date validation |
| `catalog.py`, `periods.py`, `examples.py` under the package | Shared series definitions, required observation dates and generated example claims |
| `src/antagonist_ml/training/export_reranker.py` | Validate and export the frozen checkpoint; never train on a request |
| `data/examples/`, `data/evaluation/` | 3,000 templates and 30 grounding development cases; not model accuracy benchmarks |

Runtime scoring and ordering live in `services/rag_api/reranker.py` and
`ranking_policy.py`, beside the transformer dependencies. Training remains in
the [experiment](../experiments/harel/semantic-grounding-2026-10/README.md).
Production code never imports experiments.

The selected model now has a separate [reranker-only CPU training image and uv
project](../experiments/harel/semantic-grounding-2026-10/TRAINING.md). The ML
Dockerfile here remains the lightweight exporter/test environment.

The [MS3 plan](../docs/milestones/ms3/PLAN_ms3_v2.md) proposes new ERE history,
feature, evaluation, inference and training modules, with optional locked
scientific/training dependencies. Those modules and the ERE model are not
implemented. Installing this current lightweight project does not supply them.

For another machine, restore the selected weights from the private
[GitHub release](https://github.com/harelgabainew/the-antagonist/releases/tag/series-reranker-v1).
The [H1 handoff guide](../docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md)
provides checksums, restore commands and CPU/live validation. This inference
route needs neither retraining nor Harel's local Python environment.

The following export command is only for an existing training run:

```powershell
uv run --project ml --locked python -m antagonist_ml.training.export_reranker --run experiments/harel/semantic-grounding-2026-10/runs/retrieval
docker compose --profile test run --build --rm ml-tests
```

Exports require the existing experiment checkpoint, refuse overwrite and validate
file hashes. See [setup](../services/rag_api/README.md#candidate-reranker).
The ML image provides the exporter and its tests; its default command shows help.
The old training Compose jobs, sklearn training extra, selector, verdict tree,
their datasets and model-only tests were removed. Their versioned evidence and
reproduction source remain in [Git history](../docs/research/retired-models.md).

Candidate relevance is not claim truth. A missing correct candidate cannot be
recovered by reordering. Unreviewed wording still needs clarification. Independent
human evaluation, broader coverage and Martin/Pam review remain separate work.

Reviewed topic vocabulary is in `configs/metric_phrases.json`. It was developed
against the existing golden sentences, so improved golden scores are development
regression evidence, not independent generalization. Production imports these
modules directly, never the research sandbox. The original experiment remains
unchanged. See [integration results](../golden_dataset/integration-report-2026-10-18.md).
One previously unsupported development fixture (plain "unemployment rate") is now
an accepted U.S. alias; its expectation was updated deliberately. Golden text,
labels and `checks.jsonl` were not changed.

The old regex grounder is retired from runtime; historical reference tests live
under `tests/reference/`. No production module imports experiments or test labels.
See the [current argument flow](../docs/architecture/argument-verification-flow.md).
