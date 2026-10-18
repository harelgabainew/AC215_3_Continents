# Calculations and first trained series selector

**Historical model record:** [October 18 active integration](reranker-active.md) retires the selector/verdict models and enables guarded MiniLM ordering. Old training commands require the [baseline checkout](../../research/retired-models.md). Recorded results below are preserved unchanged.

Implemented locally on 2026-10-15 on `feat/unrate-first-example`; no commit,
publication, teammate sign-off or independent human evaluation is claimed.

## New calculations

| Claim form | Meaning |
|---|---|
| `UNRATE increased by 5.13% from May 2024 to June 2024.` | Relative percentage change, rounded half up to two decimal places |
| `CPIAUCSL increased year over year in June 2024.` | June 2024 versus June 2023, exact monthly observations |
| `UNRATE annual average increased from 2023 to 2024.` | Arithmetic mean of all 12 months in each year |

Relative change requires a positive baseline. Annual means are restricted to
the three reviewed monthly series and require complete observations, consistent
units, population and FRED realtime interval. All evidence IDs are returned.
Year-over-year is separate from calendar-year averaging. Absolute amount claims
remain exact; percentage claims use the declared rounding policy. Repeating means
use exact rational comparisons; display rounding cannot change a verdict.

The frontend includes new starter examples and shows calculation basis and
whether the trained selector or rules answered. Contract version is 0.4.0.

## Dataset and model

The pilot has 288 synthetic claims, split into 192 training, 48 validation and
48 test records. Wording/date families stay together. There are 64/16/16 distinct
subjects respectively; each subject has three direction variants. Source evidence
comes from 72 exact-date FRED requests. No bulk histories or LLM-generated facts.

The model is logistic regression on Martin's pinned 768-dimensional normalized
query embeddings of the subject. It selects UNRATE, PAYEMS, CPIAUCSL or rejection;
it does not predict truth or learn arithmetic. A separate rule guard rejects
unsupported populations/adjustments/metric descriptions. Catalog IDs still work
across all 1,000 series without passing through the small classifier.

Model selection used only validation data: C=10, softmax threshold=0.4,
top-two margin=0.2, seed=2026. These scores are uncalibrated. Model JSON includes
label map, coefficients, feature/embedding/catalog revisions, data/split/code
hashes, training environment and commit/dirty-worktree metadata. The API loads
JSON coefficients without sklearn/pickle and reuses the RAG encoder via `/embed`.

## Measured results

- Selector: 48/48 synthetic test labels correct, macro-F1 1.0, with and without
  semantic scope guards. This comprises 36 correct series selections and 12
  rejections across only 16 distinct subjects in two wording/date families.
- Full pipeline with real retrieval/encoder and saved FRED evidence: 48/48
  correct outcomes, 36 verdicts, 12 abstentions, no incorrect decided claims.
- Raw semantic retrieval on the same 36 supported claims: Top-1 22/36 (61.1%),
  Recall@5 24/36 (66.7%), MRR 0.6273. Alias priority was explicitly disabled.
- Retrieval ranks 1,000 series; the classifier has only three supported labels.
  These results do not establish superiority over the entire catalog.
- Docker training reproduced the selected hyperparameters and test metrics.
  Native/Docker coefficient differences were below 1e-10.
- Live HTTP checks through the web proxy exercised nine numerical claims and
  three abstentions, including the incomplete 2026 calendar year. Each numerical
  answer was checked against independent arithmetic over returned source values.

Evidence: [live responses](evidence/calculations-model-live.json),
[selector report](evidence/series-selector-evaluation.json),
[pipeline comparison](evidence/series-selector-pipeline.json).
The model is in `artifacts/series-selector-v1/model.json` (ignored by Git).

Validation: 3,183 API/unit/contract/integration tests, 30 RAG tests, one training/
export-parity test, and 31 frontend tests passed; TypeScript/production and Docker
builds passed. The existing live regression also passed 13 direction comparisons,
six amount claims and three abstentions. Frontend validation uses component tests
and HTTP through Nginx, not a browser visual audit. External deprecation warnings
remain non-failing.

## Reproduce

```powershell
# The source-backed small dataset is already present; regenerate only intentionally.
uv run --project services/api --locked --env-file .env python scripts/build_training_dataset.py

docker compose up -d rag_api
docker compose --profile training run --build --rm train
# Set GROUNDING_MODEL_PATH=/app/artifacts/series-selector-v1/model.json in .env.
docker compose up --build -d api web

docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm rag-tests
docker compose --profile test run --build --rm ml-tests
docker compose build web
uv run --project services/api --locked python -m antagonist_ml.evaluation.evaluate
uv run --project services/api --locked python scripts/smoke_calculations.py
```

For native training use `uv run --project ml --extra training --locked python -m
antagonist_ml.training.train`. Native API startup needs the host model path,
not `/app/...`. Leave `GROUNDING_MODEL_PATH` empty for the rule baseline.

## Limits and remaining work

This is a small synthetic pilot with related authored wording, not a golden or
naturally sourced evaluation. No independent human review has occurred. Training
labels cover three series, not 1,000. Dates/operators still use a closed grammar.
Annual sums, quarterly/daily aggregation, arbitrary prose, causal claims, relative
dates, first-release vintages and new populations remain outside the supported scope.
FRED revision risk is disclosed; saved benchmark evidence makes runs repeatable,
while live checks use current data. Further model tuning needs a fresh held-out set
once these test cases are used for error-driven development.
