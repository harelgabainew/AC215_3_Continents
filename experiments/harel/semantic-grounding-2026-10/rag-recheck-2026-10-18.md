# RAG reranker recheck — October 18, 2026

> **Historical recheck before classifier retirement.** `model_role_check.py` requires the [pre-retirement checkout](../../../docs/research/retired-models.md) at `60acff1`; it cannot run against today's API model interfaces. `rag_recheck.py` needs RAG in `off` or `shadow` mode so its baseline is not already reranked. Use the [portable experiment environment instructions](README.md#files-and-reproduction); the absolute Python path below records Harel's original machine. Later [active integration](../../../docs/milestones/ms2/reranker-active.md) is a separate record.

The requested scope is a retrieval improvement: the existing embedding/Chroma
search supplies candidates and MiniLM reranks those same candidates. It does
not replace the date parser, observation client or deterministic verifier, and
this experiment does not introduce automatic top-ranked series selection.

**Result:** the frozen reranker again improves top-1 selection on the authored
challenge and team golden sets, and also improves a new diagnostic set. It still
regresses on the small official-language sample, including when context is
supplied. There is useful retrieval benefit, but no evidence of universal
improvement or better deployed verdict accuracy.

## Fresh ranking comparison

All 279 queries called the actual RAG `/search` endpoint again. This was not a
recalculation of cached predictions. The exported checkpoint was loaded and
executed on CPU using the production `SeriesReranker` implementation. The input
was only the query and original candidate documents; gold targets were used
only after inference for scoring. No training or threshold tuning occurred.

The checkpoint stayed `cross-encoder-16cd8f0835fdc919`. RAG used the existing
1,000-series / 1,288-chunk index. Baseline ordering matched the original recorded
experiment on all 224 comparable rows. Existing checkpoints, inputs, index and
production configuration were preserved.

Top-1 means the intended FRED series appears first. Recall@5 means it appears
anywhere in the five candidates; this does not measure whether a claim is true.

| Evaluation group | N | Current RAG top-1 | RAG + reranker top-1 | Fixed / regressed | Recall@5, unchanged |
|---|---:|---:|---:|---:|---:|
| Existing agent-authored challenge | 72 | 31/72 (43.1%) | 45/72 (62.5%) | 19 / 5 | 57/72 (79.2%) |
| Existing team golden claims | 131 | 64/131 (48.9%) | 72/131 (55.0%) | 14 / 6 | 98/131 (74.8%) |
| Official excerpts alone | 21 | 8/21 (38.1%) | 7/21 (33.3%) | 2 / 3 | 14/21 (66.7%) |
| Same official excerpts + stored source context | 21 | 9/21 (42.9%) | 8/21 (38.1%) | 3 / 4 | 16/21 (76.2%) |
| New agent-authored diagnostics | 28 | 17/28 (60.7%) | 21/28 (75.0%) | 7 / 3 | 26/28 (92.9%) |
| Explicit-ID / reviewed-alias controls | 6 | 6/6 | 6/6 | 0 / 0 | 6/6 |

Candidate sets and record contents were preserved on 279/279 comparisons.
All 13 queries with protected ID/alias records kept their priority. Separate
recomputation from raw responses confirmed top-1/recall counts and the balance
of fixes versus regressions. Median measured CPU reranking time was 71.6 ms
for calls with more than one candidate, using four Torch threads on this laptop.
This excludes retrieval. HTTP timings include the already enabled shadow scorer
and therefore are not a clean measurement of active-mode end-to-end overhead.

### What changed on the new diagnostics

Examples of improvements:

- Daily ten-year Treasury yield: `DFII10` (inflation-indexed) → `DGS10` (requested nominal Treasury yield).
- Weekly initial unemployment claims: `IC4WSA` (four-week average) → `ICSA` (requested weekly count).
- Upper federal-funds target limit: `DFEDTARL` → `DFEDTARU`.
- Total housing starts and building permits were each promoted to the correct series.

All three new regressions lost an explicit inflation-adjustment distinction:

- Real GDP in chained 2017 dollars: correct `GDPC1` → incorrect nominal `GDP`.
- Real retail sales in CPI-adjusted dollars: correct `RRSFS` → incorrect nominal `RSAFS`.
- Monthly real consumption in chained 2017 dollars: correct `PCEC96` → incorrect nominal `PCE`.

Those query texts and labels were frozen before their predictions. They are
reported unchanged; failures were not edited away. Two new targets were missing
from the initial five candidates, so a reranker could not recover them.

### Limits

The original challenge/golden/official cases have already been evaluated. Their
repeat establishes reproducibility against fresh retrieval, not a new untouched
holdout. Official excerpts and context variants share the same four source
documents and must not be pooled as independent samples.

The 28 new queries were authored by an agent after seeing prior results, using
pinned catalog definitions to target economic distinctions. They have no
normalized exact-text overlap with the training rows, but they are not a random
user sample, independent human annotation, or proof of concept-level independence.
No pooled headline accuracy is reported. Neither ranking score nor ranking
accuracy measures numerical-verdict accuracy.

## Why removing the older models has different effects

`model_role_check.py` created three in-memory pipeline variants inside the actual
API container. It used live RAG retrieval, live query embeddings and real FRED
observations, reusing the same evidence across variants. It did not change the
running application's settings or replace its pipeline.

For “U.S. overall civilian jobless rate increased from May 2024 to June 2024.”:

| Variant | Selected series | Authoritative result |
|---|---|---|
| Current selector + shadow verdict model | UNRATE | SUPPORTED |
| Same selector, no verdict model | UNRATE | SUPPORTED |
| Neither older model; existing rule grounder | None | Needs clarification (`series_id` unresolved) |

FRED returned 3.9% for May and 4.1% for June 2024 in this run. The deterministic
verifier calculated the result. The selector's contribution was identifying
UNRATE for this synonym; the shadow tree contributed only a separate prediction.

The reviewed “U.S. unemployment rate” alias and explicit `UNRATE` control both
remained SUPPORTED without either older model. Across all three controls,
removing only the verdict model preserved the entire authoritative claim result
after excluding its separate `verdict_model` field and volatile timestamps.
Envelope model-version/warning fields can also change when a model is removed.
This is a three-example mechanism check, not a complete selector-removal audit.

It remains reasonable to retire these older models. The verdict classifier has
no authority over the numerical result. Selector retirement can reduce accepted
wording unless that capability is deliberately replaced or relinquished.

## Implication for integration

The next integration can stay inside the RAG boundary: return the reranked
candidate order with separately identified scoring provenance, preserving exact
IDs/aliases and existing grounding/verification. Reranking alone will not change
which series the current grounder accepts, because it does not select the first
candidate. Expanding automatic series selection is a separate feature and is
not required for this retrieval-layer integration.

The evidence supports a useful optional reranking stage, with the known
official-text and real/nominal regressions recorded. Before making its order the
unconditional default, evaluate a new version addressing those failures against
separate validation/test examples. The current frozen checkpoint was not changed.

## Evidence and reproduction

- [Compact results and model-role check](results/rag-recheck-2026-10-18.json)
- [Frozen new diagnostic queries](data/rag_recheck_queries_2026_10_18.json)
- [Ranking runner](rag_recheck.py)
- [Old-model role check](model_role_check.py)

Full raw candidate documents, model outputs and API comparison records are local
under ignored `runs/rag-recheck-2026-10-18/`; their hashes are in the compact report.
Only experiment files were added or updated. No models were removed, no active
reranking was enabled, and no changes were committed or pushed in this recheck.

From the repository root, with the existing stack ready and the original
experiment outputs/exported checkpoint present:

```powershell
& 'C:\Users\gabai\.cache\antagonist-models-venv\Scripts\python.exe' experiments/harel/semantic-grounding-2026-10/rag_recheck.py --output experiments/harel/semantic-grounding-2026-10/runs/rag-recheck-repeat

# Existing API model settings are required for this in-memory comparison.
Get-Content -Raw -Encoding UTF8 experiments/harel/semantic-grounding-2026-10/model_role_check.py | docker compose exec -T api python -
```

The ranking script refuses to overwrite a prior run. This run used the existing
isolated Python 3.13 environment; version/hardware-independent checkpoint identity,
input/code hashes, library versions and RAG readiness are recorded in the result.
