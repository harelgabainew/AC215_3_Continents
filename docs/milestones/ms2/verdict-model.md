# Four-class verdict pilot

**Historical model record:** [October 18 active integration](reranker-active.md) retires the selector/verdict models and enables guarded MiniLM ordering. Old training commands require the [baseline checkout](../../research/retired-models.md). Recorded results below are preserved unchanged.

Harel's corrected modeling target is a verdict: **SUPPORTED**, **REFUTED**,
**NO_CONCLUSION**, or **OUT_OF_SCOPE**. The earlier logistic regression selects
a series only; it remains an optional helper. The new verdict model is a
scikit-learn `DecisionTreeClassifier`, selected at maximum depth 8 using
validation macro-F1 over depths 3, 5, 8 and 12. It exports a small JSON tree;
the serving API does not need sklearn. [Decision D18](../../decisions/D18-verdict-model-target.md).

The pipeline is Martin's metadata retrieval -> claim interpretation/series
selection -> bounded FRED observations -> exact calculation/verification.
The verdict classifier runs alongside the final result using 14 structured
features: capability signals, calculation availability, unresolved interpretation,
operator, exact change sign, amount presence and amount difference sign.
Arithmetic uses rational values and exact half-up rounding. The model never
receives a reference verdict, verifier verdict, explanation or reason text.

The verifier remains authoritative, as requested. Contract v0.5.0 adds the
optional `claim_results[].verdict_model` field with `verdict`, `model_version`
and `mode: "shadow"`. Existing result fields retain their meanings; the older
`INSUFFICIENT_EVIDENCE`/eligibility representation remains the verifier's API.
The four model labels are separate. The UI shows the prediction under
**Definition & provenance**, marked as evaluation only. Disagreement cannot
change the main verdict. An outage is an HTTP error, not a training label.

## Dataset and limits

`ml/data/training/verdict_v1.jsonl` contains 1,206 synthetic examples derived
from 36 recorded FRED observation pairs across UNRATE, PAYEMS and CPIAUCSL.
The cases include correct/opposite directions, equality, tiny changes, correct
and overstated/understated amounts/percentages, missing evidence, incompatible units/vintages,
ambiguous interpretations, causal/forecast claims and unsupported capabilities.
Invented numeric observations explicitly identify their source as synthetic.
No new FRED downloads are needed to generate or train this pilot.

| Split | Cases | Source pairs | Date families |
|---|---:|---:|---:|
| Train | 810 | 24 | 8 |
| Validation | 192 | 6 | 2 |
| Test | 204 | 6 | 2 |

All mutations of a source pair stay together. Audits reject cross-split families,
source pairs, exact claim text or individual dated observations. Reference labels
are assigned independently during generation and checked against the verifier.
The validator contributes calculation availability, not its verdict, to features.

The exported model scored 204/204 on this synthetic test partition, macro-F1 1.0.
This is **not** an independent golden-set or real-language accuracy estimate:
the partitions share scenario templates and engineered policy features, and
development checks informed feature changes. The model largely approximates
the existing verifier. The main test uses supplied structured interpretations,
not successful raw-language parsing. Causal/forecast detection is limited to
explicit word patterns; unrecognized wording can remain NO_CONCLUSION.
Next evaluation should use independently authored, human-reviewed raw claims
with frozen evidence, including ambiguous and unsupported cases.

Artifact: `artifacts/verdict-v1/model.json`, version
`tree-verdict-8d99ff641f5bcd5d`. [Evaluation report](evidence/verdict-model-evaluation.json)
includes per-class metrics, confusion matrix, split counts, dataset and source
hashes and training versions. [Live checks](evidence/verdict-model-live.json)
record actual API responses, not application fixtures.
The final model also matched all 12 [live calculation/abstention cases](evidence/verdict-calculations-live.json),
including percentages, annual means, year-over-year comparisons and incomplete
years. These are development/regression checks, not an independent acceptance set.

## Reproduce

```powershell
# Optional deterministic regeneration from the already-recorded source pairs.
uv run --project services/api --locked python -m antagonist_ml.data.verdict_dataset
# Train offline in the existing ML Docker image.
docker compose --profile training run --build --rm train-verdict
# Or train locally.
uv run --project ml --extra training --locked python -m antagonist_ml.training.train_verdict
```

Model artifacts and `.env` are not committed. Start the base stack using the
[root quickstart](../../../README.md#setup-and-installation), train the artifact above, then set
`VERDICT_MODEL_PATH=/app/artifacts/verdict-v1/model.json` in root `.env`.
Run `docker compose up --no-deps --build -d api`, followed by
`docker compose restart web`. Leave the variable empty to disable shadow inference. Host Python
uses an absolute host artifact path instead of `/app/...`; the same applies to
`GROUNDING_MODEL_PATH`. Missing/incompatible configured artifacts fail readiness.

```powershell
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm ml-tests
docker compose build web
uv run --project services/api --locked python scripts/smoke_verdict_model.py
```

Validation: 3,203 API/unit/contract/integration tests; two real sklearn training
and portable-inference tests; 32 frontend tests plus TypeScript/production build.
The live smoke script checks all four model labels through the web proxy,
including incomplete evidence and unsupported GDP annual averaging. Tests also
force a wrong model prediction and verify that the displayed verifier result
stays unchanged. No independent human review or broad language accuracy is claimed.
