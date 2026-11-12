# Evaluation report — recorded pilots and semantic grounding

**October 18 update:** [Active RAG validation](../milestones/ms2/reranker-active.md)
rechecks 279 queries, records the dollar-basis guard, compares live factual
results before/after retirement and documents remaining regressions. The
selector/verdict rows below are historical; those models are now removed.
The diagnostic cases informed the guard and are not untouched holdout data.

Original report owner: Harel. Reviewer: Martin (review pending). Original report
updated October 17; dated follow-ups remain distinct. Navigation reconciled on
November 4, 2026 without rerunning evaluation or changing saved results.

## Later integrated application evidence

The early 1/174 record below is an **archived pre-integration baseline**, not the
latest implemented coverage. Preserve it and its original responses.

| Recorded run | Result | Interpretation |
|---|---|---|
| [October 18 compositional integration](../../golden_dataset/integration-report-2026-10-18.md) | 163/174 exact label matches (93.68%); zero request errors | Reviewed grounding/verification extensions exercised through the real stack; unchanged MiniLM weights |
| [October 20 command check](../../README.md#latest-command-check-october-20-2026) | 159/174 (91.38%); four HTTP 503 errors | Later provider/realtime behavior affected the run; remaining label/eligibility mismatches persist |

These are different dated executions on reused team-authored claims, not fresh
measurements or independent generalization estimates. Improved application
coverage came from explicit interpretation/calculation changes; do not attribute
it to retraining MiniLM. Later MS3 evidence is recorded separately below.

## November 6 ERE integration evidence

**Later operational evidence:** the
[November 11 cloud record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
contains a live factual API verdict, request logs and a successful Vertex ERE
snapshot/selection/validation run with bundle loading. It contains no cloud ERE
diagnostic request, held-out forecast score or MiniLM training run; cloud
reranking is off. These deployment checks do not replace the measurements below.

The later [Vertex/W&B experiment](../../experiments/pam/reranker-vertex-ai/README.md)
records six completed MiniLM training runs. Ranking top-1 improved from 0.8543
before training to 0.9108–0.9160 on 762 reused development queries, depending on
device and epochs. These results do not measure production EmbeddingGemma
retrieval, whole-application verdict accuracy or held-out forecasting. The
experimental checkpoints were not promoted.

The [offline reproduction](../milestones/ms3/evidence/ere-stage1-2026-11-06/README.md)
matches Martin's notebook and the packaged selection algorithm on the same
frozen FRED histories. The [service record](../milestones/ms3/evidence/ere-stage2-2026-11-06/README.md)
and [application record](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
separate synthetic offline tests, real HTTP/Docker checks and live Jev/FRED/browser
execution. These establish reproducibility and integration behavior, not an
independent forecasting score or causal accuracy. Predictor selection is in-sample;
held-out comparison and uncertainty remain open. [Martin's review handoff](../milestones/ms3/ERE_MARTIN_REVIEW.md)
lists the precise review questions without implying his acceptance.

Jev's earlier [integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md)
and dated argument experiments have their own development/replay limitations.
Neither they nor this ERE work rewrite the October measurements below.

## October 18 joint review and raw-text application evaluation

Martin added `scripts/evaluate_golden.py` and 15 scoring regression tests. The
tool sends each original sentence through the live web/API path, keeps all rows
in the denominator, separates interpretation abstention from missing evidence,
and refuses to overwrite reports. It does not pass the golden check specification
to the application or rewrite labels. Its original [174-response record](../milestones/ms2/evidence/martin-2026-10-18/golden-raw-text-live.json)
is preserved unchanged.

| Evidence | Recorded result | Meaning |
|---|---|---|
| Joint review of first 20 golden labels | 20/20 labels confirmed together | Existing labels visible; item-level observation notes not supplied; not independent annotation |
| Application on those 20 original sentences | 1/20 exact matches; 19 abstentions | Human label agreement is not application accuracy |
| Application on all 174 golden sentences | 1/174 exact matches (0.57%); 173 abstentions; zero request/validation errors | Narrow raw-language interpretation coverage |
| Decided numerical outputs | 1/1 correct; zero wrong decided verdicts | One answered claim cannot establish broad accuracy |

The saved responses contain 141 unresolved `interpretation` cases and 32
unresolved `series_id` cases. The closed grammar and reviewed-alias requirements
limit which retrieved evidence can authorize a numerical verdict. Applied
reranking in 171 responses does not imply successful grounding. The sole decided
claim is the 30-year Treasury comparison, correctly refuted using 4.15% versus
5.11%. These metrics describe reused team-authored sentences with frozen labels,
not an untouched benchmark or a fresh revalidation of every label against FRED.

The integration review recomputed both metric tables from the saved raw responses
and unchanged dataset, rather than treating the report's summary as proof. The
[completion plan](../milestones/ms2/completion-plan-2026-10-18.md#full-golden-raw-text-evaluation-october-18)
records the exact model, dataset hashes, timestamps and remaining limitations.
Earlier ranking experiments below answer a different question from this raw-text
application evaluation.

## Earlier model evaluations

| Evaluation | Recorded evidence | Interpretation |
|---|---|---|
| Three-series selector | [Grouped synthetic pilot](../milestones/ms2/calculations-and-selector.md) | Bounded label/wording test, not broad natural-language accuracy |
| Four-class verdict model | [Synthetic verdict pilot](../milestones/ms2/verdict-model.md) | Structured-input policy approximation, not successful raw-language interpretation |
| A/B retrieval and C/D interpretation | [Full experiment results](../../experiments/harel/semantic-grounding-2026-10/README.md) | Source-separated metrics, failed interpretations, real FRED checks and live coverage audit |
| A's shadow deployment | [Integration validation](../milestones/ms2/reranker-shadow.md) | Checkpoint parity, rule-preserving ranking and unchanged live responses |

The rule-preserving reranker re-evaluation used 224 previously evaluated
single-target examples: 72 agent-authored challenge claims, 131 team golden
claims and 21 official excerpts. Top-1 ranking changed from 43.1% to 62.5%,
48.9% to 55.0%, and 38.1% to 33.3%, respectively. Recall@5 is unchanged because
the model reorders the same five candidates. These are not deployed verdict
accuracy gains or an untouched independent benchmark.

The official prose comes from four releases and lacks surrounding context in
that comparison. The report also records a context sensitivity test, shared
observation dates, inconsistent coverage labels, one-seed training and uncertainty
estimates. C/D produced unsafe numeric outputs from wrong interpretations in
isolated tests and were not adopted. Independent human-reviewed natural claims,
broader robustness evaluation and automatic grounding remain outside this release; independent review remains pending.
