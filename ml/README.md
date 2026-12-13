# Inference, training and statistical modeling

## Runtime path

The [inference package](src/antagonist_ml/inference/) contains extraction, context, confidence, typed grounding and calendar logic. The API orchestrates those modules. It requests metadata candidates, checks that each operation is representable, retrieves observations and calculates verdicts. See [argument verification](../docs/architecture/argument-verification-flow.md).

The [confidence policy](../docs/engineering/ms4-review-safeguards.md) controls routing and abstention. A model’s selected-choice score and an indicator’s retrieval rank answer different questions. Neither establishes the truth of a claim.

## Reranker training

- [Frozen recipe](../experiments/harel/semantic-grounding-2026-10/README.md) supplies development data, shared retrieval and the original trainer. Run `just test-training` for the isolated suite.
- [Vertex pipeline](../experiments/pam/reranker-vertex-ai/README.md) trains, compares and publishes eligible candidates. Run `just test-training-pipeline` for the CPU tests.
- [Serving](../services/rag_api/README.md) reads the published checkpoint independently of its image digest. See [promotion and refresh](../infra/runbooks/ms5-release-automation.md).

Keep golden answer files and retired research code outside production imports. Development-set gains do not establish held-out accuracy.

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

Use the [model handoff](../artifacts/README.md) for an existing compatible local checkpoint. Use the export procedure below only for an existing training run.

```powershell
uv run --project ml --locked python -m antagonist_ml.training.export_reranker --run experiments/harel/semantic-grounding-2026-10/runs/retrieval
docker compose --profile test run --build --rm ml-tests
```

The exporter validates file hashes and refuses to overwrite an existing directory.

The [earlier training notes](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/ml/README.md) preserve development measurements, historical export instructions and dataset limitations.
