# C/D: small-transformer fine-tuning comparison

**Result: actual fine-tuning improves some language understanding, but neither
C nor D is ready to integrate.** All earlier classical models and results are
preserved.

This is one exploratory comparison requested after the classical external-test
results were known. The same frozen data are reused without adding phrases,
changing labels or tuning against external scores. These results therefore do
**not** constitute fresh, untouched independent confirmation.

## Training that actually ran

`understanding_neural.py` fine-tunes the full
`sentence-transformers/all-MiniLM-L6-v2` transformer at pinned revision
`1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. It uses mean-pooled representations
for nine categorical C heads and the four-class D head, and token representations
for a five-label BIO date-role head. Calendar normalization, date-span decoding
and final metadata/calendar checks reuse the classical experiment's deterministic
functions. This is encoder and classification-head training, not frozen-embedding
classification and not generative JSON fine-tuning.

The protocol was saved before training:

- 1,800 train rows / 494 validation rows; seed 42; three epochs; batch size 16;
  maximum 192 subword tokens; dropout 0.1.
- AdamW: encoder learning rate `2e-5`, new heads `1e-3`, weight decay 0.01;
  10% linear warmup followed by linear decay; gradient clipping at 1.0.
- Loss: average C categorical cross-entropy, class-balanced D cross-entropy,
  and BIO cross-entropy with the non-date `O` class weighted 0.1.
- Select the checkpoint maximizing the validation average of C core exact match
  and D macro-F1. Apply the same validation-only <=5% nonanswerable acceptance
  constraint when choosing the D threshold. No external-test checkpoint selection.

The model had **22,812,546 trainable parameters**. Training took approximately
14 seconds on the local RTX 4070 Laptop GPU. Validation progression:

| Epoch | C core exact match | D macro-F1 | Selection objective |
|---|---:|---:|---:|
| 1 | 0.1236 | 0.9619 | 0.5428 |
| 2 | 0.2725 | 1.0000 | 0.6362 |
| 3, selected | 0.3062 | 0.9905 | 0.6484 |

The selected answerability threshold was 0.25. Transformer weights demonstrably
changed: the encoder checksum moved from
`45a3f1a3de9850015587100bbeb583128c8f61e91987e5fad4252142bbb1fd47` to
`7f89cac4384144aa36ccd754cb465aabf8640edb00500c89bdd27a61d54800b5`.
The complete saved checkpoint SHA-256 is
`af01710f0cba6304205cbf3d9ba50320d896a936a9902dcde8a17ac76790fa89`.

## Held-out comparisons

These metrics use the same seven core / eleven full fields and annotation caveats
as [the classical experiment](understanding-notes.md).

| Set | Neural C core exact | Classical C core exact | Neural D macro-F1 | Classical D macro-F1 |
|---|---:|---:|---:|---:|
| Metadata-derived test | 189/406, 46.55% | 1/406, 0.25% | 1.0000 | 0.8336 |
| Independent agent-authored challenge | 13/72, 18.06% | 16/72, 22.22% | 0.5593 | 0.4015 |
| Team golden comparable subset | 22/61, 36.07% | 23/61, 37.70% | 0.2179 | 0.2442 |
| Official-release excerpts | N/A | N/A | N/A: omitted source context | N/A |

Full-schema C exact match was 152/406, 2/72 and 7/61 respectively. The known
geography-label mismatch remains visible in full-schema metrics. D macro-F1
keeps all four classes even when a small test set lacks one of them.

The neural model generalized direction words better. On the challenge, operator
accuracy rose from **69.44% to 90.28%**, but series accuracy fell from **45.83%
to 23.61%**. On the metadata test, operator accuracy improved from 0.25% to
63.30%. A three-epoch, many-class series head did not solve semantic grounding;
better direction extraction did not improve complete claim specifications.
The series head is a **closed-label classifier**: it can predict only series IDs
present in its training labels. Entirely held-out housing IDs cannot be predicted
at all. This structural limitation differs from a retriever that can score newly
available catalog entries; the comparison must retain that distinction.

## Acceptance is still unreliable

| Set | Raw false eligibility acceptance | After threshold and guards | Accepted rows | Known unsupported or wrong core interpretation |
|---|---:|---:|---:|---:|
| Metadata test | 0/138 | 0/138 | 286 | 134/286, 46.85% |
| Challenge | 22/40, 55% | 3/40, 7.5% | 20 | 11/20, 55% |
| Golden | 23/29, 79.31% | 1/29, 3.45% | 17 | At least 8/17; three accepted answerables lack comparable C annotations |

The challenge gate accepted only 17/72 answerable rows. Of those, eight still had
wrong core fields. Three additional accepted rows were annotated nonanswerable.
The stricter-looking acceptance result therefore combines substantial rejection
with substantial interpretation error. It is not deployment evidence.

These are pre-verification eligibility and interpretation measures. Actual final
verdict errors require the separate downstream experiment with real observations.
The official excerpts were run but remain unscorable for C/D accuracy because
their annotations require source context not supplied to the text-only model.
The experimental gate accepted none of those 24 excerpts.

The separate real-FRED downstream run subsequently tested the 20 accepted
challenge interpretations with the existing deterministic verifier. Eighteen
received numerical verdicts: nine had both the correct interpretation and verdict,
and nine used a wrong interpretation. Three numerical verdicts were opposite to
the corresponding reference result, and two were issued on nonanswerable claims.
These error counts overlap and must not be summed. The source report is
`runs/downstream/neural-summary.json`. Correct arithmetic did not repair the
incorrect semantic inputs.

## Files and reproduction

`runs/understanding-neural/` contains `protocol.json`, `history.json`,
`selection.json`, `labels.json`, `model.pt`, tokenizer/configuration files, four
metrics reports, and matching `*-predictions.jsonl` files. The predictions have
the same `learned_spec`, `learned_status`, `constrained_accept` and guard fields
as the classical run, allowing the same real-observation downstream evaluator.
An inference audit removed all gold labels and date annotations from ten inputs;
predicted fields, statuses and probabilities were unchanged.
The compact checked-in provenance record is
`results/understanding-neural-provenance.json`; it includes the protocol,
selection, epoch history, invariance evidence, and artifact checksums. The training
script checksum still matches the recorded pre-training checksum.

```powershell
$python = 'C:\Users\gabai\.cache\antagonist-models-venv\Scripts\python.exe'
$experiment = 'experiments/harel/semantic-grounding-2026-10'
& $python "$experiment/understanding_neural.py" train --data "$experiment/data/development.jsonl" --output "$experiment/runs/understanding-neural"
& $python "$experiment/understanding_neural.py" evaluate --data "$experiment/data/development.jsonl" --output "$experiment/runs/understanding-neural" --report-name development-test
& $python "$experiment/understanding_neural.py" evaluate --data "$experiment/data/challenge.jsonl" --output "$experiment/runs/understanding-neural" --split all --report-name challenge
& $python "$experiment/understanding_neural.py" evaluate --data "$experiment/data/golden.jsonl" --output "$experiment/runs/understanding-neural" --split all --report-name golden
& $python "$experiment/understanding_neural.py" evaluate --data "$experiment/data/official_releases.jsonl" --output "$experiment/runs/understanding-neural" --split all --report-name official-releases
```

The data are still mostly metadata-derived, agent-authored or team-authored;
fine-tuning a transformer does not turn them into an independent natural-claim
benchmark. Keep this model in experiments and retain the current bounded parser
and deterministic verifier while reviewing the next data and architecture choices.
