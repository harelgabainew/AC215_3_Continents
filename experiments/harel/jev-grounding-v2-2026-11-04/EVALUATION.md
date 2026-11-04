# Jev grounding v2 evaluation — November 4, 2026

The recorded hybrid preserves the current grounder's successful interpretations and adds useful coverage on the authored challenge. It reaches **37/40 on the reserved challenge versus 20/40 for the baseline**, with no observed regressions or new unsafe acceptances. **Jev alone is substantially weaker on the existing full-schema golden set: 90/174 versus 173/174.** These results support further evaluation of a guarded fallback, not replacement of the production grounder. No production integration was made.

## Final comparison

“Exact” means the complete grounded predicate matches the reference, or an explicit abstention matches an abstention reference. Dates, all alternative readings, transforms, aggregation, quantities, precision, units and direction matter. This is interpretation accuracy, not factual-verdict accuracy.

| Cohort | Current grounder | Jev full-schema adapter | Baseline-first hybrid | Hybrid regressions / improvements |
|---|---:|---:|---:|---:|
| Existing golden regression, 174 | 173/174 | 90/174 | 173/174 | 0 / 0 |
| Authored development challenge, 40 | 22/40 | 33/40 | 37/40 | 0 / 15 |
| Reserved authored challenge, 40 | 20/40 | 33/40 | 37/40 | 0 / 17 |
| Explicit-ID catalog compatibility, 1,000 | 995/1,000 | 736/1,000 | 995/1,000 | 0 / 0 |

The five catalog exceptions are future-dated source templates, explained below; they are not five newly demonstrated parsing defects.

Per-case evidence and grouped scores are retained in the [evidence archive](results/evidence.zip). The `runs/...` paths below are exact archive members, not tracked repository files; they resolve after extraction. The [comparison summary](results/comparison-summary.json) is directly browsable.

- Golden: Jev (`runs/h2-model-golden-final/scored.json`), hybrid (`runs/h4-replay-golden-final/scored.json`), baseline (`runs/baseline-golden-api-explicit-k5.json`).
- Development: Jev (`runs/h2-model-dev-final/scored.json`), hybrid (`runs/h4-replay-dev-final/scored.json`), baseline (`runs/baseline-dev-api-explicit-k5.json`).
- Reserved challenge: Jev (`runs/h2-model-blind-final/scored.json`), hybrid (`runs/h4-replay-blind-final/scored.json`), baseline (`runs/baseline-blind-api-explicit-k5.json`).
- Catalog: Jev (`runs/h2-model-catalog-final/scored.json`), hybrid (`runs/h4-replay-catalog-final/scored.json`), baseline (`runs/baseline-catalog-1000-k5.json`).

The separate narrow atomic experiment (`runs/h1-atomic-final/results.json`) scores **60/60**: 30 original regressions and 30 paraphrases, against the [recorded fixed-pool baseline's 42/60](../jev-grounding-2026-11-04/results/first-comparison.json). It uses only UNRATE, PAYEMS and CPIAUCSL and six legacy fields. It cannot represent the full schema's thresholds, alternative readings, annual means, cross-series relations and richer changes. Its tuned development result is not evidence of 100% accuracy on the broad task.

## What the hybrid contributed

[hybrid.py](hybrid.py) preserves a valid native baseline claim unchanged. It checks explicit source identifiers and known unit incompatibilities, then considers Jev only after an explicit baseline abstention. Selection receives text, raw predictions/statuses and the shared candidates; it receives no reference answers, case IDs or exact-match flags. The result records its origin.

| Cohort | Outputs preserved from baseline | Jev fallback outputs | Deterministic guard outputs | Improvements attributable to Jev / guards |
|---|---:|---:|---:|---:|
| Golden | 163 | 11 | 0 | 0 / 0 |
| Development | 14 | 24 | 2 | 13 / 2 |
| Reserved challenge | 10 | 30 | 0 | 17 / 0 |
| Catalog | 995 | 5 | 0 | 0 / 0 |

Fallback counts include abstentions. Hybrid results were produced by **offline replay of recorded model outputs**, with zero additional provider calls. They do not measure deployed fallback latency or cost.

The two development guard improvements are `challenge-dev-37` (percentage points applied to the CPI index) and `challenge-dev-38` (explicit UNRATE replaced by California's CAUR). These are deterministic improvements, not model successes. The original baseline proposed both interpretations; its later numerical verifier would reject the CPI unit mismatch. The scorer therefore distinguishes two unsafe **proposals** from one unsafe **acceptance** after static validation. This distinction does not claim that the live application returned a wrong factual verdict.

All baseline-correct cases remain correct in the recorded hybrid, including correct abstentions. Every output attributed to `baseline` equals its original native `raw_claim`, retaining precision and interpretation policy. This observed result is not a guarantee that future model fallbacks cannot turn a correct abstention into a false acceptance.

## Reserved challenge detail

The reserved set contains 30 groundable claims and 10 required abstentions. The hybrid grounds **27/30 positives correctly** and abstains on **10/10 negatives**. Its three remaining misses are abstentions, not incorrect accepted interpretations.

| Predicate category | Cases | Baseline exact | Jev exact | Hybrid exact |
|---|---:|---:|---:|---:|
| Comparisons, including cross-series and annual means | 15 | 4 | 11 | 13 |
| Levels / thresholds | 12 | 3 | 10 | 11 |
| Absolute / percentage-point changes | 2 | 2 | 1 | 2 |
| Relative-percent change | 1 | 1 | 1 | 1 |
| Required abstention | 10 | 10 | 10 | 10 |

The reserved model record (`runs/h2-model-blind-final/results.json`) shows the unresolved examples:

- `challenge-blind-12`: “In July 2021, New York's unemployment rate was approximately 5.10%.” The model selected no matching metric; the hybrid abstained.
- `challenge-blind-22`: “The U.S. trade deficit was smaller in March 2023 than in February 2023.” The model selected BOPGTB with a deficit-magnitude view; that series/view combination is not reviewed, so the representation guard rejected it. The reference uses BOPGSTB.
- `challenge-blind-23`: “On August 1, 2023, the 5-year Treasury yield exceeded the 30-year Treasury yield.” The model did not supply the second metric; the hybrid abstained.

No policy, candidate rule, label or threshold was changed after these reserved outcomes were inspected.

## Catalog coverage and reference caveats

The catalog cohort uses one existing `higher` template per indexed series, with its original metadata endpoint dates. Actual indexed exact-ID searches returned each expected identifier. Production policy returns a singleton exact-ID hit and skips learned reranking in this situation. This tests compatibility and availability across the catalog; it does not demonstrate semantic retrieval accuracy across 1,000 natural-language subjects. The remaining 2,000 `lower`/`unchanged` templates were not evaluated by Jev in this broad run.

| Catalog frequency | Cases | Baseline / hybrid exact | Jev exact |
|---|---:|---:|---:|
| Annual | 83 | 81 | 52 |
| Daily | 159 | 159 | 107 |
| Monthly | 502 | 501 | 432 |
| Quarterly | 190 | 188 | 94 |
| Weekly | 64 | 64 | 51 |
| Not applicable | 2 | 2 | 0 |

Five metadata endpoints exceed the fixed reference date, **2026-10-18**: FEDTARMD and GDPC1CTM end in 2029, GDPPOT and NROU in 2036, and POP in December 2026. The original synthetic references contain positive comparisons, while historical grounding deliberately abstains on these future dates. All three final arms abstain on all five. Keep the unmodified **995/1,000 reference score** visible; separately, the baseline and hybrid preserve **995/995 remaining historical endpoint interpretations**. Do not relabel these five after observing predictions or describe them as new model coverage. See catalog cases (`runs/cases-catalog-1000.json`).

The golden set also has one known ambiguity: `cpi-oct-2025` says “Consumer prices” but specifies only CPIAUCSL in its reference. The baseline/hybrid preserve both CPIAUCSL and CPIAUCNS readings and receive no exact-match credit. The reference remains unchanged. Missing-observation and negative-baseline golden examples still have valid grounding targets; later numerical abstention is a different stage.

## Controls, audit and limits

The [freeze record](final-freeze.json) pins `jev-1.14.0`, `full-semantic-v4`, the hybrid policy and source hashes at **14:56:03 UTC**, before the reserved model run began at **14:56:17 UTC**. The 80 authored challenges were frozen earlier; their SHA-256 is `a0d17067279c814c92605cf6878bad8b199dfd98058907a2145917b4f06ead6b`.

A final offline audit recomputed all eight model/hybrid scoring reports using [score_results.py](score_results.py), checked per-case candidate hashes and IDs, verified unchanged native baseline outputs, confirmed all frozen source hashes, and checked the pre-reserved-run timestamp. All checks passed. Final full-schema model runs had no provider/schema-error outcomes; errors and invalid proposals nevertheless cannot earn abstention credit, as covered by [scoring tests](test_score_results.py). [Semantic guard tests](test_semantic.py) cover dates, target order, identifier preservation, quantity precision and annual-mean representation. Future checks depend on the frozen semantic adapter's supplied reference date; hybrid replay itself does not independently recalculate temporal eligibility.

Interpret the results within these limits:

- The golden and atomic sets are known regression/development material. The new challenges are agent-authored, not independently human-reviewed. The reserved split separates authored claim families but reuses linguistic patterns and was known to its author. It is a reserved iteration test, not a human-held-out natural-claim benchmark.
- Golden/development/reserved final runs share API retrieval augmented by actual explicit-ID lookup. That context includes existing parser-based API supplementation, so “Jev alone” describes interpretation after shared retrieval, not an entirely parser-free system. [Retrieval findings](RETRIEVAL_FINDINGS.md) distinguish raw RAG, deployed API and explicit-ID augmentation.
- Typed model selections determine meaning; schema-valid JSON does not establish correctness. Quantity spans are literal, but temporal/unit spans are best-effort provenance. Model confidence thresholds are development choices, not calibrated correctness probabilities.
- This is one recorded final run per cohort, following development iterations. It establishes neither repeat-run stability nor broad statistical safety; zero unsafe acceptances on the small authored negative set is limited evidence.
- No numerical FRED histories were fetched or evaluated for these scores. Multi-claim argument structure, inference validity, forecasting/ERE quality, production latency and production integration remain outside this experiment.
