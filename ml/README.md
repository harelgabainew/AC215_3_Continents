# Jev interpretation, reranker export and offline ERE

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../docs/milestones/ms4/documents/STATUS_MS4.md). Published application `56a0c2d`
passed all GitHub Tests jobs; cloud deployment and independent model acceptance
remain separate. The detailed component commands below remain authoritative.

Harel and Martin share MS3 implementation; the existing experiment and its
recorded authorship remain unchanged. The project's fine-tuned neural model is
the MiniLM cross-encoder in RAG. The ERE pilot separately fits a monthly lagged
regression offline and serves its frozen selection report. The frozen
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
| `src/antagonist_ml/ere/` | Offline monthly-history snapshots, guarded features and predictor selection; lightweight artifact loader used by the internal ERE service |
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
Dockerfile here keeps a lightweight exporter/test environment and adds separate
optional `ere` and `ere-tests` targets.
The `ere-pipeline` target adds the
`services/ere/vertexpipeline/ere_pipeline_steps` package to the scientific image
for cloud snapshot/select/validate steps; it does not add MiniLM training.

The [ERE integration plan](../docs/milestones/ms3/ERE_INTEGRATION_PLAN.md) separates
the implemented offline foundation, report serving and optional application
context from future held-out evaluation and forecasting. Cloud bundle production
and report serving now have [recorded November 11 evidence](../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md);
that deployment used RAG reranking off and did not train/deploy the MiniLM model.
Default ML installation remains lightweight; the scientific dependencies require
the explicit locked `ere` extra.

The opt-in preparation compiler in `inference/preparation.py` retains exact quotations and typed context, proposes supported checks, and consumes named Jev field/coverage/link reviews. It does not infer factual truth. `check_periods.py` expands full range intervals and yearly lookbacks; a source/context date guard prevents model-invented years. See the [flow and limitations](../docs/architecture/claim-preparation-flow.md).

## Offline ERE pilot

The [standalone report service](../services/ere/README.md) consumes the frozen
bundle through `ere/artifacts.py`, a standard-library-only validator. It does not
import these scientific modules. The live argument pipeline can request the
frozen diagnostic after passed factual gates and exact metric checks; report
attachment and forecasting evaluation are separate capabilities.

The [pilot profile](../configs/ere_pilot.yaml) reproduces Martin's seven-series
monthly setup: UNRATE as target, CPIAUCSL as the claim predictor and five controls,
from January 2000 through September 2025. ADF selects levels or one monthly
percentage transformation; BIC selects a common lag order and removes whole
predictor blocks while preserving target lags. Calendar gaps, invalid values and
unsuitable designs are explicit errors. This is an in-sample diagnostic, with no
causal verdict, held-out predictive claim or calibrated forecast interval.

Run from the repository root. Replace `my-new-run` with a fresh directory name;
snapshot and report commands refuse to overwrite an existing output directory.
Only snapshot acquisition needs `FRED_API_KEY` from `.env`:

```powershell
uv run --link-mode copy --project ml --extra ere --locked --isolated --env-file .env python -m antagonist_ml.ere.runner snapshot --config configs/ere_pilot.yaml --output artifacts/ere/my-new-run/history
uv run --link-mode copy --project ml --extra ere --locked --isolated python -m antagonist_ml.ere.runner select --config configs/ere_pilot.yaml --snapshot artifacts/ere/my-new-run/history --output artifacts/ere/my-new-run/selection
```

The first command freezes observations, acquisition/vintage metadata and hashes.
The second checks that snapshot and writes a new report bundle with profile,
coefficients, feature order, selection history, sample dates and dependency/source
identities. It makes no FRED calls. Use the same snapshot for independent replay;
a new acquisition can differ because FRED revises observations. The pilot's CPI
transformation is not the app's year-over-year inflation definition.

For the optional container environment and offline test image:

```powershell
docker build --target ere -f ml/Dockerfile -t antagonist-ere .
docker run --rm antagonist-ere
docker build --target ere-tests -f ml/Dockerfile -t antagonist-ere-tests .
docker run --rm --network none antagonist-ere-tests
```

The `ere` image prints runner help by default. See the
[test guide](../tests/README.md#offline-ere-checks) for local test commands and the
separate CI job. The [stage 1 evidence](../docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md)
records the initial checks and limitations. The subsequent
[stage 2 record](../docs/milestones/ms3/evidence/ere-stage2-2026-11-06/README.md)
records successful scientific-container execution after Docker recovered. Local
checks do not establish a completed CI run or cloud deployment. The later cloud
record above documents a Vertex AI snapshot → select → validate run and serving
of its selected bundle. Promotion is explicit, not automatic after validation.
It remains in-sample model selection, not held-out forecast or causal evidence.
Production uses the promoted package rather than importing the notebook;
serving is handled by the separate service above.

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
