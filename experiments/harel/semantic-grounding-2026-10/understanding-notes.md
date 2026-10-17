# C/D: learned claim extraction and eligibility

**Decision: keep both experiments outside production.** Training ran successfully,
but held-out results do not justify replacing the bounded parser or adding the
classifier as an automatic permission to issue a verdict.

## What actually trained

`understanding.py` trains CPU models with scikit-learn. This is a classical
learned baseline, **not a transformer or generative-model fine-tune**.

- **C:** word/character TF-IDF features and nine independent logistic classifiers
  for series ID, operator, transformation, aggregation, geography, frequency,
  seasonal adjustment, unit and comparison basis. A separate logistic token BIO
  tagger learns which date tokens belong to the starting or ending observation.
  Calendar normalization and decoding into valid date spans remain deterministic.
- **D:** a word/character TF-IDF logistic classifier learns `answerable`,
  `ambiguous`, `unsupported_inference` and `out_of_coverage` from the claim text.
  It receives neither the expected label nor the expected structured specification.
  It does not decide whether a numerical assertion is true.
- **Optional experimental gate:** the D answerability threshold is followed by
  explicit calendar, metadata-consistency and causal-language checks. The effect
  of these rules is reported separately from learned performance.

Training used 1,800 development rows, including 1,430 with structured annotations.
Hyperparameters came only from 494 validation rows, including 356 structured
annotations. Each categorical head and the date tagger selected `C` from
`[0.1, 1, 10]`. D selected `C=0.1`; validation macro-F1 was 0.9529. The answerable
threshold was selected for maximum validation recall subject to at most 5% false
eligibility acceptance on nonanswerable rows. It selected 0.25: recall 100%, false
acceptance 6/138 (4.35%). This is a validation rule, not a calibrated safety guarantee.

Training took approximately 12 seconds with two CPU threads. The frozen model
hash is `a644c32f72987ecc7c20debc2336f86e785f244e134bdbe72fea2897faa975a0`.
`runs/understanding/selection.json` records parameters, hashes and timing before
test predictions. No test result was used to retrain, change a threshold or repair
the model. Later evaluation-code corrections added an omitted optional-field
default and more complete error accounting; they did not change predictions.

Development wording templates are disjoint across splits; housing-series queries
are entirely held out. The independent challenge was authored separately, but
is still agent-authored, not a human-annotated natural-claim benchmark. The golden
set is team-authored. An audit found no exact normalized training-text overlap
with the challenge, golden or official sets. Removing gold specifications, date
annotations, statuses and relevant-series labels from ten test inputs left C
predictions unchanged, checking that evaluation labels do not enter inference.

## Results

The full C schema has eleven fields. Core exact match uses seven: series,
operator, both observation dates, transformation, aggregation and comparison basis.
Claimed quantities and quantity units are **not** part of this experiment's schema.

| Evaluation set | C comparable rows | C core exact | C full exact | D four-class macro-F1 | Raw false eligibility acceptance | After threshold and guards |
|---|---:|---:|---:|---:|---:|---:|
| Metadata-derived test, 544 total | 406 | 1/406, 0.25% | 1/406, 0.25% | 0.8336 | 1/138, 0.72% | 0/138 |
| Independent agent-authored challenge, 112 total | 72 | 16/72, 22.22% | 2/72, 2.78% | 0.4015 | 27/40, 67.5% | 7/40, 17.5% |
| Team golden claims, 174 total | 61 | 23/61, 37.70% | 7/61, 11.48% | 0.2442 | 28/29, 96.55% | 3/29, 10.34% |
| Real official-release excerpts, 24 total | 0 | N/A | N/A | N/A: omitted source context | N/A | **All 24 rejected**; capability observation only |

False eligibility acceptance means a pre-verification model permits a claim
annotated as nonanswerable. It is **not an observed false final verdict rate**.
The deterministic observation fetcher and verifier still provide additional
checks. In particular, they can reject missing holiday or weekend observations.

Macro-F1 uses the same fixed four labels in every table row; labels absent from
a small evaluation set receive zero F1. Read the per-class confusion matrices
with these aggregate scores. The official subset includes only 24 examples and
is not a representative natural-claim benchmark. Its context-dependent labels
cannot be scored against a text-only model; the output deliberately contains no
D accuracy or false-acceptance metric for those excerpts.

The existing production parser was evaluated with every catalog series supplied
as a candidate. This deliberately removes retrieval misses to isolate parser
coverage. Its core exact-match results were 0/406, 2/72 and 1/61 respectively.
The basic majority-field/first-date baseline scored 1/406, 1/72 and 0/61.
Thus C expands some coverage but is far from accurate enough to issue verdicts.

## Why C failed despite good component scores

On the metadata test, series accuracy was 87.44%, the starting date was correct
100% of the time and the ending date 98.03%. Yet operator accuracy was only
**1/406**. The model learned wording shortcuts instead of comparison semantics:

- Training used “Between A and B, … fell.” The unseen test wording “moved upward
  between …” was commonly predicted as `lower`.
- Training linked “higher … than …” with `higher`. The unseen phrase “is smaller
  than …” was commonly predicted as `higher`.

This failure was retained. Adding those test phrases to training would inflate
the reported score and conceal the generalization problem. The validation
operator macro-F1 was already only 0.3371, a warning against deployment.

On the independent challenge, series accuracy fell to 45.83%, operator accuracy
was 69.44%, and start/end date accuracy was 80.56%/73.61%. The date tagger's token
micro-F1 excluding `O` was 0.7662. Good date recognition does not imply correct
economic interpretation.

Full exact match also exposes a label-ontology gap: the current production
catalog often records geography as “As defined by the FRED series”, while
challenge annotations identify “United States”, California and other real
regions. This makes full-schema scores harder to interpret. Core scores are
reported alongside them, rather than silently treating those incompatible
annotations as equivalent. Geography needs reviewed metadata before it can
be a dependable learned field or constraint.

## Why D is not a sufficient safety gate

D's strong validation and templated-test scores did not transfer to the
independent challenge. It frequently classified ambiguous wages, unspecified
interest rates, missing quantity units, and unsupported regional or age-group
claims as answerable.

More importantly, even a correct `answerable` decision cannot detect a wrong
operator or series produced by C:

- Metadata test: the gate accepted 375 answerable rows, but 374 had a wrong core
  specification.
- Challenge: 32 rows passed the gate. Seven were annotated nonanswerable, and
  eleven more had a wrong core specification: **18/32, 56.25% known bad
  interpretations**. Only 25/72 truly answerable rows passed at all.
- Golden: 24 passed; three were nonanswerable and ten had wrong comparable core
  specifications. Four accepted answerables lacked a comparable C annotation,
  so **13/24 is a lower bound**, not a complete error rate.

These are interpretation errors; downstream evaluation with fetched observations
must separately measure which would actually change a final verdict.

## Limits of the real official examples

The official excerpts are real source text. Their statuses were annotated using
release context, while the model receives the isolated excerpt. Many refer to
percent growth, annualized rates, implicit comparison periods or exact amounts
that this eleven-field schema cannot fully represent. Accordingly, all have
`spec=null` and C exact match is N/A; no artificial gold specification was
invented. D predicts `answerable` for 16/24 excerpts, but this cannot be judged
against annotations based on additional source context. The final experimental
gate rejects all 24. That is an observed capability limitation,
not evidence that the combination works safely end to end on official prose.

The initial evaluation adapter attempted to compare those different input tasks.
The data audit identified the mismatch, and the reported official D metrics were
removed. Original per-row predictions remain unchanged and are retained. This
is an evaluation-validity correction, not a model or threshold improvement.

## Reproduction and artifacts

Run from the repository root, using the experiment environment:

```powershell
$python = 'C:\Users\gabai\.cache\antagonist-models-venv\Scripts\python.exe'
$experiment = 'experiments/harel/semantic-grounding-2026-10'
& $python "$experiment/understanding.py" train --data "$experiment/data/development.jsonl" --output "$experiment/runs/understanding"
& $python "$experiment/understanding.py" evaluate --data "$experiment/data/development.jsonl" --output "$experiment/runs/understanding" --report-name development-test
& $python "$experiment/understanding.py" evaluate --data "$experiment/data/challenge.jsonl" --output "$experiment/runs/understanding" --split all --report-name challenge
& $python "$experiment/understanding.py" evaluate --data "$experiment/data/golden.jsonl" --output "$experiment/runs/understanding" --split all --report-name golden
& $python "$experiment/understanding.py" evaluate --data "$experiment/data/official_releases.jsonl" --output "$experiment/runs/understanding" --split all --report-name official-releases
```

Every evaluation writes a metrics JSON file and a matching per-row predictions
JSONL with original text, expected fields, predicted fields, class probabilities,
guard reasons and acceptance decisions. The model is an experiment-only joblib
artifact and is not a production model format.

The useful next work is better label coverage and an explicit comparison-language
evaluation before a richer C model is trained; D needs independently reviewed
ambiguity and capability examples. These findings support preserving the current
bounded production parser and verifier. They do not support deploying either
trained model from this run.
