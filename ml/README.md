# Jev interpretation, reranker export and ERE fitting

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../docs/milestones/ms4/STATUS_MS4.md). Published application `56a0c2d`
passed all GitHub Tests jobs; cloud deployment and independent model acceptance
remain separate. The detailed component commands below remain authoritative.

Harel and Martin share MS3 implementation; the existing experiment and its
recorded authorship remain unchanged. The project's fine-tuned neural model is
the MiniLM cross-encoder in RAG. ERE separately fits a lagged regression on
demand for each eligible relationship. The frozen
EmbeddingGemma encoder remains required for retrieval; it was not trained by
this project. Neither model makes the deterministic factual verdict.

| Location | Responsibility |
|---|---|
| `src/antagonist_ml/inference/argument_extraction.py`, `argument_context.py` | Source spans, statement attributes, asserted links and inherited context |
| `src/antagonist_ml/inference/jev_grounding.py`, `jev_questions.py`, `grounding_compiler.py` | Sequential model selections and native typed compilation; no numerical truth decisions |
| `src/antagonist_ml/inference/check_periods.py` | Exact monthly, quarterly, reviewed annual/fiscal and daily/weekly observation requirements |
| `src/antagonist_ml/inference/time_resolution.py` | One reference clock, relative periods and frequency-aware date validation |
| `catalog.py`, `periods.py`, `examples.py` under the package | Shared series definitions, required observation dates and generated example claims |
| `src/antagonist_ml/training/export_reranker.py` | Validate and export the frozen checkpoint; never train on a request |
| `src/antagonist_ml/ere/` | Fresh FRED history acquisition and parsing, calendar aggregation, guarded features and predictor selection used by the internal ERE service |
| `data/examples/`, `data/evaluation/` | 3,000 templates and 30 grounding development cases; not model accuracy benchmarks |

Runtime scoring and ordering live in `services/rag_api/reranker.py` and
`ranking_policy.py`, beside the transformer dependencies. Training remains in
the [experiment](../experiments/harel/semantic-grounding-2026-10/README.md).
Production code never imports experiments.

**November 19 relative-date integration:** the active source-candidate path now
offers explicit `last month` as the previous calendar month of the request's
local reference date. Jev still selects the operand; the decoder retains its
original span and anchor, and the compiler emits the existing `resolved_periods`
provenance. Other relative expressions such as `the month before` remain outside
this narrow addition. See the [tests and live record](../docs/milestones/ms4/evidence/relative-month-integration-2026-11-19/README.md).

The selected model now has a separate [reranker-only CPU training image and uv
project](../experiments/harel/semantic-grounding-2026-10/TRAINING.md). The ML
Dockerfile here keeps a lightweight exporter/test environment and adds a separate
`ere-tests` target. Default ML installation remains lightweight; the scientific
dependencies require the explicit locked `ere` extra.

## ERE fitting

`src/antagonist_ml/ere/` holds the method behind the [ERE service](../services/ere/README.md):
`live.py` fetches fresh FRED histories and aligns calendars, `features.py` and
`selection.py` fit the model, and `history.py` parses FRED responses strictly.
ADF selects levels or one percentage transformation; BIC selects a common lag
order and removes whole predictor blocks while preserving target lags. Calendar
gaps, invalid values and unsuitable designs are explicit errors. This is an
in-sample diagnostic, with no causal verdict, held-out predictive claim or
calibrated forecast interval. The method was adapted from Martin's
`predictor_selection_design.ipynb` at `6ae860e`; production code does not import
the notebook.

The offline snapshot/select runner, its pilot profile and the Vertex AI pipeline
built on them were removed on November 30, 2026. Their stage 1/2 and November 11
cloud records remain history. See the
[test guide](../tests/README.md#offline-ere-checks) for local and Docker test commands.

## Existing reranker export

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
