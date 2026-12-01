# Phase 6 reranker comparison

December 1, 2026. Real local checkpoint inference; no training or cloud promotion.
Recommended local mode: **shadow**. Cloud was freshly inspected and remains off.

## Compatibility repair

The installed checkpoint was trained on `fred-series-document-v2`, while retrieval
now returns v3 documents. The old strict loader refused this pair. The repair
reconstructs genuine original v2 chunks using the pinned legacy cleaner and the
unchanged 120-word chunker. For each retrieved v3 chunk, scoring uses the closest
original v2 chunk by token Jaccard overlap, with first-chunk tie breaking.
The separately versioned adapter is `legacy-v2-nearest-chunk-1`.

Weights, tokenizer, manifest and catalog/embedding validation remain intact.
Returned documents remain v3; Jev still receives the current retrieval documents.
This restores a compatible scoring representation, not a newly trained model.
Exact-ID and reviewed-alias protection remains in the final ordering policy.

## Frozen comparison

The 24 purpose-written metadata queries were frozen before measurement: 12
development and 12 reserved controls. They are not independently reviewed model
acceptance data. Off, shadow and active used the same recorded candidate pools,
checkpoint and scoring policy. Full inputs/results are in
[the evidence directory](../evidence/phase6-2026-12-01/README.md).

| Measurement | Observed |
| --- | --- |
| Expected series ranked first, baseline | 9 / 22 evaluable cases |
| Expected series ranked first, active | 12 / 22 evaluable cases |
| Top-rank improvements | 5: real PCE, employment NSA, federal funds, negation, monthly level |
| Top-rank regressions | 2: real GDP, alias case |
| Proposed order changed | 22 / 24 cases |
| Expected series absent from pool | 4: CPI NSA, unemployment rate, long real query, rate versus count |
| Off versus shadow applied order | Identical |
| Returned retrieval documents | Unchanged |

The denominators overlap: a missing expected series can still belong to the 22
rank-evaluable cases. A changed ranking is not a factual accuracy improvement.
Reranking cannot recover candidates absent from the pool.

## Downstream check and decision

The paired GDP runs supplied the recorded off/active candidate orders to real Jev
grounding and the factual pipeline. **Both returned `no_schema`**, so this pair
provides no demonstrated improvement in a completed factual verdict. One initial
off run finished provider work but the measurement script failed while reading
provenance; its calls were retained and the explicit rerun was recorded.

Do not activate globally from these results. Shadow permits real scoring and
observable proposed order while preserving current grounding inputs/order.
Before active promotion, expand independently reviewed retrieval cases, resolve
the missing-candidate failures, and repeat paired grounding/verification tests.
No logit threshold is a truth probability.
