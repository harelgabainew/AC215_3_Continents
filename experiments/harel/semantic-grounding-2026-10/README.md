# Semantic grounding experiments - October 17, 2026

**October 18 application update:** A now actively reorders RAG candidates under
`preserve-rules-dollar-basis-v2`; the older logistic selector and verdict tree
are retired. See [release results](../../../docs/milestones/ms2/reranker-active.md)
and [baseline recovery](../../../docs/research/retired-models.md). The original
A/B/C/D results below remain research history. `model_role_check.py` requires
pre-retirement commit `60acff1`. `rag_recheck.py` requires RAG off/shadow to avoid
evaluating already-reranked candidates as its baseline.

**October 18 recheck:** [Fresh RAG comparison and old-model role check](rag-recheck-2026-10-18.md)
reruns 279 searches with the frozen reranker, including 28 new diagnostic queries.
It confirms gains on authored/golden claims and records remaining official-text
and real-versus-nominal regressions. It does not enable active reranking or remove
models; the original experiment below is retained unchanged.

**Historical October 17 follow-up:** A's frozen checkpoint first received an optional
[RAG shadow integration](../../../docs/milestones/ms2/reranker-shadow.md), recording
alternative rankings while preserving application results. The October 18 active
integration is linked above. The report below describes the original experiment;
B/C/D remain experimental and automatic reranker-based selection is still deferred.

**The cross-encoder reranker is the best candidate for further investigation. None of these experiments is ready for automatic production selection.** The trained retriever improves the authored challenge but regresses on other sources; extraction and ambiguity models expose substantial interpretation errors. Correct arithmetic does not make a wrong interpretation safe.

The previously approved reference-time/relative-date grounding work was published to `main` as [ca25e86](https://github.com/harelgabainew/the-antagonist/commit/ca25e8695f4c2d25272128a10bc327f0bf3e49ed). This investigation was recorded at `19ee48a` on `experiments/semantic-grounding-models`, before the separate shadow integration at `6f27e45`. At that experimental baseline, no experimental weights, selection logic or dependencies were installed in the application, and no existing model was removed. Publishing these experiment files alongside the integration does not deploy B/C/D.

## What was tested

| Direction | Actual experiment | Present conclusion |
| --- | --- | --- |
| A: rerank candidates | Fine-tuned `cross-encoder/ms-marco-MiniLM-L6-v2`, weighted binary cross-entropy, four hard negatives per positive | Most promising incremental change; needs broader evaluation and a safe selection policy |
| B: retrieve candidates | Fine-tuned `sentence-transformers/all-MiniLM-L6-v2`, contrastive MultipleNegativesRankingLoss with hard negatives | Retain as research/fusion candidate; do not replace the current retriever |
| C: extract a claim specification | Trained TF-IDF/logistic field classifiers and date-role tagger; separate small-transformer comparison | Current results do not support replacing the bounded parser |
| D: decide verification eligibility | Trained four-class classifier, validation-selected threshold, explicit guards; separate small-transformer comparison | Eligibility is not enough to detect a wrong extracted interpretation |

The original proposal describes keyword retrieval. **The actual baseline already uses EmbeddingGemma-2 and Chroma semantic search**, plus exact-ID handling and reviewed aliases. This experiment compares against that live service, an ablation without those rules, lexical TF-IDF, untuned MiniLM, pretrained cross-encoders, tuned models and fusion: 12 retrieval systems in total. Ranking scores are not calibrated correctness probabilities.

The two retrieval neural models trained for three fixed epochs, seed 42, learning rate `2e-5`, maximum length 256. Training used 1,430 positive queries and four unique hard negatives each. The bi-encoder used batch 8; the cross-encoder used batch 16. Training took approximately 35 and 43 seconds respectively on the RTX 4070 laptop GPU. There was no test-set hyperparameter search. Detailed revisions, hashes and histories are in [training provenance](results/training-provenance.json).

## Data and independence

| Data | Size | What it establishes |
| --- | ---: | --- |
| Pinned real FRED catalog | 1,000 series, 1,288 chunks | Search corpus and actual economic metadata |
| Metadata-derived development examples | 1,800 train / 494 validation / 544 test | Controlled training and wording-template checks; 200 selected series |
| Separately agent-authored challenge | 112 total; 72 answerable | Different authored language, ambiguity and coverage cases; 67 answerable target series |
| Existing team golden dataset | 174 total; 131 single-target retrieval examples | Separate team-authored claims with deterministic FRED checks |
| Actual BLS/BEA release excerpts | 24 excerpts from four releases; 21 single-target retrieval examples | Small convenience sample of real published prose, annotated by an agent |

Training templates and test wording are disjoint. Housing is held out from supervised examples; all 94 housing-related catalog IDs are excluded from supervised negatives as well. The catalog remains searchable, as it would at inference. No normalized exact training text overlaps the challenge, golden or official sets. That is **not** proof of independent concepts, paraphrases or observations.

Each neural training recipe used one seed and a small fixed epoch budget. This is a comparative first experiment, not a multi-seed robustness study or an exhaustive search for the best achievable model.

The audit found two important weaknesses, preserved rather than corrected after evaluation:

- **30 development answerable rows request dates outside pinned coverage**: 16 train, four validation, ten test. Their labels mean a specified interpretation, while some challenge `out_of_coverage` labels incorporate evidence availability. This inconsistency particularly limits D.
- **178 of 203 unique test series/date pairs also occur in training.** This is a wording/family experiment, not a temporal or observation holdout.

There is no independently human-reviewed, naturally sampled user benchmark here. The 112 challenge rows are independently authored by another agent; the 174 golden claims are team-authored. The 24 official excerpts are real source language but are nonrandom and share four source documents. They do not substitute for the proposal's suggested 200 human-annotated natural test claims. See [data provenance and interpretation rules](data/README.md) and the [reproducibility audit](results/audit.json).

## Retrieval results

Each cell is **top-1 accuracy / Recall@5**, in percent. Only answerable examples with one target series are included. Recall@5 asks whether the right series appears anywhere in the first five; it does not measure whether the app is allowed to issue a verdict.

| System | Authored challenge, n=72 | Team golden, n=131 | Official excerpt only, n=21 |
| --- | ---: | ---: | ---: |
| Lexical TF-IDF | 30.6 / 65.3 | 28.2 / 58.0 | 14.3 / 47.6 |
| **Current RAG** | **43.1 / 79.2** | **48.9 / 74.8** | **38.1 / 66.7** |
| Untuned MiniLM retriever | 30.6 / 70.8 | 38.9 / 72.5 | 23.8 / 61.9 |
| B: fine-tuned retriever | 58.3 / 88.9 | 47.3 / 69.5 | 14.3 / 42.9 |
| Pretrained reranker, current top 5 | 48.6 / 79.2 | 45.0 / 74.8 | 38.1 / 66.7 |
| **A: tuned reranker, current top 5** | **62.5 / 79.2** | **55.0 / 74.8** | **33.3 / 66.7** |
| Tuned reranker, lexical + B fusion top 20 | 56.9 / 91.7 | 58.8 / 86.3 | 42.9 / 66.7 |

![Retrieval comparison](results/retrieval-comparison.png)

A improves challenge top-1 by 19.4 percentage points and golden top-1 by 6.1 points. Its unchanged Recall@5 is expected: reordering five candidates cannot recover an absent series. Fusion increases candidate coverage but is more complex and is not consistently best at rank one. Fine-tuning B produces 99.3% top-1 on the metadata-template test, yet only 14.3% on isolated official excerpts: the template score alone would be misleading.

For A versus current RAG, descriptive paired series-cluster bootstrap 95% intervals are +7.9 to +31.9 points on the challenge and -2.9 to +15.3 points on golden. The latter includes no improvement. These are convenience-sample uncertainty estimates, not population guarantees or multiple-comparison-corrected claims. Official examples share source documents, so their 21 rows are not independent evidence of broad transfer. All 48 recomputed system/dataset metric combinations agree with the saved evaluation outputs. [Full metrics](results/retrieval.csv), [intervals](results/paired-bootstrap.json), [individual improvements and regressions](results/ranking-changes.json).

Official excerpts often omit essential surrounding context. A separate test supplies the stored source context, without labels, series IDs or calculation annotations. On the same 21 rows, current RAG reaches **42.9 / 76.2**, B **28.6 / 52.4**, and A **38.1 / 76.2**. Thus even with context, this small real-language test does not establish an improvement from A or B. No model was retrained for this sensitivity test.

One concrete improvement: the reranker changes an unadjusted nonfarm-payroll query from `PAYEMS` to the correct `PAYNSA`. One regression: B changes the official labor-force-participation excerpt from the correct `CIVPART` to `GS3M`, a Treasury yield. All failures remain in the results.

Warm single-query CPU measurements, four threads, 50 queries: B median **7.6 ms**, p95 **9.9 ms**; A reranking five candidates median **66.2 ms**, p95 **93.6 ms**. A's timing excludes candidate retrieval. These are local descriptive measurements, not a controlled production speedup or startup/load test.

## Extraction, ambiguity and actual verification

The classical C baseline predicts nine categorical fields and two dates. The seven-field core score checks series, both dates, comparison direction, transformation, aggregation and comparison basis. Full match adds geography, frequency, seasonal adjustment and units. Claimed quantities and quantity units are absent from this experiment's extraction schema.

| Classical baseline | Metadata test | Independent authored challenge | Comparable golden claims |
| --- | ---: | ---: | ---: |
| C: complete core interpretation | 1/406 (0.25%) | 16/72 (22.2%) | 23/61 (37.7%) |
| D: nonanswerable claims incorrectly accepted, raw | 1/138 | 27/40 | 28/29 |
| D: same count after threshold and guards | 0/138 | 7/40 | 3/29 |

C learned comparison-wording shortcuts: a sentence containing "moved upward between" was often interpreted as a decrease. D cannot detect a wrong operator or series just because the sentence itself is answerable. Full match is also affected by inconsistent geography annotation between catalog and authored claims. [Detailed classical methods, field metrics and failure analysis](understanding-notes.md).

**A small-transformer comparison was also actually fine-tuned.** It jointly trains the MiniLM encoder, nine extraction heads, a date-role tagging head and a four-class eligibility head: 22.8 million trainable parameters, three epochs, seed 42. Encoder weight hashes changed, confirming this was not merely training a classifier over frozen embeddings. Validation selected epoch three and threshold 0.25. This follow-up was chosen after the classical external results were known; it reused the unchanged tests and is exploratory, not a new untouched confirmation.

On the authored challenge, neural C achieves **13/72 (18.1%)** core exact match. Operator accuracy improves to 90.3%, but series accuracy falls to 23.6%. Neural D macro-F1 improves from 0.4015 to 0.5593; raw false eligibility remains **22/40**, falling to **3/40** after guards. Its 46.6% extraction exact match and 1.0 eligibility macro-F1 on the metadata test do not transfer to these authored claims. Both extraction approaches use closed series-label classifiers, so they cannot generate unseen series IDs; that design is an additional limitation for family generalization. [Neural experiment details](understanding-neural-notes.md), [training and inference-audit provenance](results/understanding-neural-provenance.json).

Feeding the classical C/D output into the **existing deterministic verifier with captured real FRED observations** produced 29 numeric verdicts on the 112 challenge claims. Only 14 had both the correct interpretation and verdict; **15 used a wrong interpretation**, including eight opposite numeric verdicts and five numeric verdicts on nonanswerable claims. These subsets overlap. A coincidentally correct verdict from the wrong series counts as an interpretation error. This is an isolated experiment, not deployed application behavior.

The neural C/D combination produced 18 numeric verdicts: **nine correct interpretations/verdicts and nine wrong interpretations**, including three opposite verdicts and two outputs on nonanswerable claims. Neither trained combination earns deployment. This result rejects these particular models/data recipes; it does not establish that claim-extraction or ambiguity modeling is inherently unsuitable.

A separate in-memory stress test connects top-ranked series to unknown subjects in the existing parser's supported grammar, preserving exact/reviewed aliases. It deliberately does not claim a safe confidence threshold:

| Ranking used by stress adapter | Challenge: correct interpretation + verdict / 72 | Wrong-interpretation numeric outputs | Golden: correct interpretation + verdict / 61 | Wrong-interpretation numeric outputs |
| --- | ---: | ---: | ---: | ---: |
| Current RAG top rank | 8 | 9 | 9 | 6 |
| B top rank | 12 | 5 | 10 | 6 |
| A current-top-5 reranker | 13 | 5 | 12 | 3 |
| Tuned fusion top-20 reranker | 10 | 7 | 15 | 1 |

Only 21/72 challenge and 23/61 golden sentences match this grammar at all. Better ranking helps some of those sentences, but choosing the first result unconditionally still creates errors. **These adapter numbers are not results from an integrated production reranker.**

The actual unchanged app also received all **286 golden/challenge requests through its HTTP proxy/API**, with zero HTTP errors: 174 golden yielded one numeric verdict and 173 clarification responses; 112 challenge yielded three numeric verdicts and 109 clarification responses. This is coverage of these particular inputs, not 286 correct fact checks. The request contract was valid; it has no missing confirmation field. The conservative full-sentence grammar and current three-series selector explain most abstentions. See [production response audit](results/production-audit.json).

The 282 abstentions comprise 219 grammar rejections, 61 series-grounding rejections and two temporal rejections. For 97 golden and 55 challenge claims the correct series was already in the top five, but interpretation still abstained. Three extra live controls with explicit `UNRATE`, explicit `DGS2`, or the required U.S. geography succeeded, confirming that the request shape works.

All four numeric outputs agree with their fetched observations; three also have comparable gold specifications, all correct. The remaining claim, headline CPI rising from January to February 2024, exposes a policy difference: production defaults to seasonally adjusted CPI, whereas the challenge requires an explicit adjustment choice. Both adjusted and unadjusted CPI rose in this case, so it is not an observed false verdict. A confirmed example is the 30-year Treasury claim: 4.15% on October 19, 2022 versus 5.11% on October 19, 2023 correctly refutes "was lower." The historical relative-date example with reference date March 15, 2024 resolves "last month" to February and verifies unemployment rising from 3.7% in January to 3.9% in February using currently published observations.

## Real-provider checks

- Fetched dated FRED observation snapshots for 107 target series, with additional series fetched when a model selected a different target. No fabricated observation fallback was used.
- Recomputed all **174 golden labels** with the repository's original check specifications and real observations: **174 unchanged, zero errors**. This validates the existing annotations/calculations, not model interpretation.
- Checked 23 selected series definitions against live metadata: no title/unit/frequency/adjustment mismatches.
- Verified 24 actual BLS/BEA excerpts against primary-source text. All require richer extraction than this directional schema; C accuracy on them is therefore N/A.
- Checked **12 original-release quantities against the corresponding historical FRED vintage: 12 passed**. Examples include February 2024 payroll growth of 275,000 and June 2024 headline CPI declining 0.1% month over month. These are direct annotated arithmetic checks, not learned extraction or full verification of all 24 excerpts. Source URLs and vintage policy are in [data/README.md](data/README.md).

## Original proposed next steps, before runtime integration

1. Consider A as a shadow reranker first: record alternative rankings while retaining existing rules, ambiguity handling and deterministic arithmetic. Its scores must not automatically authorize a verdict.
2. Obtain a broader, independently human-reviewed evaluation set. Include source context, adjustment, geography, real/nominal distinctions, quantities, causal claims and unavailable observations. Freeze it before further development.
3. Correct the training-label ontology and coverage inconsistencies in a **new dataset version**. Add balanced comparison-language examples and quantify generalization before another extraction experiment. Do not patch these frozen tests into training.
4. Keep B, C and D as experimental artifacts for now. Decide whether any later version earns integration using correct interpretation plus correct verdict, abstention errors, and runtime cost together.

## Files and reproduction

For new model A training, use the [locked CPU training workflow](TRAINING.md).
It has a reranker-only command, Docker image and dedicated tests. The research
commands below remain the historical broader CUDA workflow and environment.

For the selected model A's application inference, use the
[H1 release and restore guide](../../../docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md).
The commands below reproduce the broader research workflow: `retrieval.py`
trains both A and B and evaluates multiple retrieval systems, not just the
deployed model. They are not required for Martin's M1 startup.

Without a saved manifest and `--resume`, the script resolves current upstream
model revisions and records them for that new run. The recorded original
revisions are in `results/training-provenance.json` and the exported manifest.
Use a new output/export directory for new training; do not overwrite the
selected checkpoint or edit hashes to make different weights look identical.

| Location | Responsibility |
| --- | --- |
| `dataset.py`, `data/build_challenge.py`, `data/*.jsonl` | Frozen training/evaluation examples and provenance |
| `live_evidence.py`, `data/check_official_vintages.py` | Real-provider observations and independent numerical checks |
| `retrieval.py`, `official_context.py` | A/B training, 12-system evaluation and context sensitivity |
| `understanding.py`, `understanding_neural.py` | Classical and neural C/D experiments |
| `downstream.py`, `retrieval_downstream.py` | Actual API test and isolated interpretation-to-verifier experiments |
| `audit.py`, `report.py` | Hash/leakage checks, independently recomputed metrics and plots |
| `results/` | Compact versionable results, provenance, failures and figures |
| `runs/`, `cache/` | Ignored local checkpoints, predictions, logs and provider snapshots |

Use Python 3.13 and the isolated environment. The run used PyTorch 2.13.0+cu130, Sentence Transformers 6.1.0 and Transformers 5.19.0; `requirements-freeze.txt` records the exact environment. On Windows use a short environment path to avoid package long-path failures. Installation is from the repository root because the two editable packages use relative paths. The CUDA build needs a compatible NVIDIA driver; CPU runs must use a suitable PyTorch build instead. No production dependency files were changed.

```powershell
# From the-antagonist/. Choose a short environment path on your own machine:
$venvPath = 'C:\venvs\antagonist-models'
$python = Join-Path $venvPath 'Scripts/python.exe'
$experiment = 'experiments/harel/semantic-grounding-2026-10'

# For a new environment only (the recorded CUDA recipe):
# uv venv $venvPath --python 3.13
# uv pip install --python $python -r "$experiment/requirements-freeze.txt"

# Frozen files are already provided. These reproduce them from the pinned catalog:
& $python "$experiment/dataset.py"
& $python "$experiment/data/build_challenge.py"
& $python "$experiment/live_evidence.py" --prepare-only

# FRED_API_KEY is loaded without printing it. Existing snapshots are reused.
uv run --no-project --python $python --env-file .env python "$experiment/live_evidence.py"
uv run --no-project --python $python --env-file .env python "$experiment/data/check_official_vintages.py"

# Requires the normal RAG service at localhost:8001. --resume reuses matching weights.
& $python "$experiment/retrieval.py" --data "$experiment/data/development.jsonl" --eval-data "$experiment/data/challenge.jsonl" "$experiment/data/golden.jsonl" "$experiment/data/official_releases.jsonl" --output "$experiment/runs/retrieval" --device cuda --resume --cpu-benchmark
& $python "$experiment/official_context.py" --data "$experiment/data/official_releases.jsonl" --model-dir "$experiment/runs/retrieval" --device cpu

# Classical C/D commands, including every evaluation split, are in understanding-notes.md.
& $python "$experiment/understanding.py" train --data "$experiment/data/development.jsonl" --output "$experiment/runs/understanding"

# Neural C/D training and evaluation commands are in understanding-neural-notes.md.
& $python "$experiment/understanding_neural.py" train --data "$experiment/data/development.jsonl" --output "$experiment/runs/understanding-neural" --device cuda

# After C/D evaluation; use .env only when a requested evidence snapshot is missing.
uv run --no-project --python $python --env-file .env python "$experiment/downstream.py" experimental
uv run --no-project --python $python --env-file .env python "$experiment/downstream.py" experimental --understanding-run understanding-neural --experiment-name neural
uv run --no-project --python $python --env-file .env python "$experiment/retrieval_downstream.py"

# Requires the existing live app proxy at localhost:5175. Stored responses support resume.
& $python "$experiment/downstream.py" production
& $python "$experiment/audit.py"
& $python "$experiment/report.py"
```

The checked-in reports summarize this dated run. Reusing cached observations reproduces this evidence; deleting caches and refetching uses later revised data and is a new evidence run. Checkpoints, per-row predictions and raw provider responses remain local under ignored paths; a fresh checkout must rerun training/evaluation before rebuilding reports. Use the supplied frozen JSONL files for exact dataset hashes: local Git attributes preserve their bytes, while regeneration on another OS can change newline bytes. Fixed seeds and pinned revisions improve reproducibility, but exact GPU weights are not promised across hardware/library changes.

Primary implementation references: [cross-encoder training](https://sbert.net/docs/cross_encoder/training_overview.html), [sentence-transformer losses](https://sbert.net/docs/package_reference/sentence_transformer/losses.html), [MiniLM retriever model](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), [MiniLM cross-encoder model](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2), and [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html).
