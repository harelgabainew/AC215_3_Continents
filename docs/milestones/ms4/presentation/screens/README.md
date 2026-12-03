# Refreshed slide screenshots — December 3, 2026

These captures use the frontend at code baseline
`6da5ba22f7ca415bf9e219e99bf1c6da07b3f69a`. A browser replay served the unchanged
December 1 real hosted Claim and Discussion receipts through the normal read
endpoints. It made no new analysis submissions or provider calls and reported
no browser runtime errors.

| File | Slide | View |
| --- | --- | --- |
| [claim-current.png](claim-current.png) | 3 | Current Claim evidence page |
| [claim-facts-current.png](claim-facts-current.png) | 4 | The two factual cards and their relationship gate, cropped from the same page |
| [arbiter-current.png](arbiter-current.png) | 5 | Current renderer displaying the original accepted arbiter report |

The figures, claims and generated prose have not been rewritten for the slides.
The green relationship gate indicates that the factual checks passed; it does
not prove the asserted inference. Slide 4 states that distinction explicitly.
The original ERE and latency measurements remain labeled December 1.

Original hosted receipt summary:
[December 1 cloud validation](../../evidence/release-2026-12-01/cloud-validation-summary.json).
The local full receipts and capture log are retained under
`artifacts/release-2026-12-01/` and
`artifacts/ms4-slides-refresh-2026-12-03/`; they are not published as a new cloud test.

## Separate current cloud check

An authenticated read-only check of RAG `/ready` on December 3 returned:

- Service ready: `true`; revision `antagonist-rag-00014-fx7`, receiving 100% of traffic.
- Reranker mode: `active`; available: `true`; error: `null`.
- Model: `cross-encoder-c870529a20a52977`.
- Ranking policy: `preserve-rules-dollar-basis-v2`.
- Retrieved and model document versions: `sentence-notes120-overlap1-v3`.

This supports the current status on slide 9. It does not establish the new model's
quality. The slide's 9/22 and 12/22 chart remains the earlier checkpoint's
December 1 development diagnostic.
