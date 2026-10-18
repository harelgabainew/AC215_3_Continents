# Evaluation report — recorded pilots and semantic grounding

**October 18 update:** [Active RAG validation](../milestones/ms2/reranker-active.md)
rechecks 279 queries, records the dollar-basis guard, compares live factual
results before/after retirement and documents remaining regressions. The
selector/verdict rows below are historical; those models are now removed.
The diagnostic cases informed the guard and are not untouched holdout data.

Owner: Harel. Reviewer: Martin (review pending). Updated October 17, 2026.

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
