# Retrieval findings — November 4, 2026

Increasing the raw candidate pool from five to twenty improves golden target-series
coverage, but leaves 27 of 163 in-catalog cases without all required alternatives.
The deployed API fills those gaps using its existing compositional parser and
additional indexed lookups. That result must remain separate from raw RAG recall.
Source-explicit ID supplementation fixes one additional positive dev retrieval
miss; one positive dev case still lacks its target series.

These are **candidate-availability measurements**, not correct grounding, factual
verification or Jev accuracy. Golden references were consulted only after retrieval;
no target labels or expected IDs were injected into requests. The challenge dev set
is agent-authored, and follow-up retrieval strategies were examined during
development. Initial retrieval analysis kept blind results closed. The separately
marked blind section below was added only after the final freeze and completion
of all model/retrieval calls; no tuning followed that inspection.

## What each arm actually does

| Arm | Candidate source and boundary |
| --- | --- |
| Raw k5 / k20 | Actual `/search`, `semantic_only: false`, using the full indexed catalog and active trained reranker. Existing exact-ID/reviewed-alias protections remain visible. |
| Actual API k5 | The production `SeriesRetriever` starts with raw k5, then appends real indexed IDs requested by its existing compositional parser. The final pool can exceed five. |
| Fixed-prefix k20 | Every golden query receives the same prefix: `Economic indicator described by this claim: `. This is a separate query strategy, not a replacement for the original export. |
| Raw + fixed-prefix union | Deduplicated original k20 followed by new prefixed k20 results; no truncation. |
| API + source-explicit IDs | Preserves the frozen API pool and appends actual exact lookups for source-marked IDs. Parentheses/backticks/`series ID` and conservative leading-ID recognition are case-insensitive; longer reviewed phrases suppress misleading leading tokens. |

The trained model scores only the **first five initial candidates**, even when
k=20; later candidates are `skipped`. Exact-ID singleton results also skip neural
scoring. See [SeriesReranker.rank](../../../services/rag_api/reranker.py#L68),
[CandidateReranker.observe/apply](../../../services/rag_api/reranker.py#L131),
[leading-ID retrieval](../../../services/rag_api/chroma_store.py#L145),
[production API supplementation](../../../services/api/src/antagonist_api/retrieval.py#L22),
and the experiment's [source-ID augmentation](retrieval.py#L227) and
[source recognition policy](explicit_ids.py).

## Golden: 174 inputs retained, 163 in-catalog recall cases

Eleven outside-catalog cases remain in every export but are excluded from target
recall. Eighteen in-catalog references allow multiple readings. **Any-reading**
coverage means the pool contains every series needed by at least one admissible
reading. **Strict** coverage requires the union of series needed by all admissible
readings. Neither measure checks the selected transformation, date or quantity.

| Arm | Any-reading coverage | Strict coverage | Strict misses |
| --- | ---: | ---: | ---: |
| Raw k5 | 123/163 (75.5%) | 119/163 (73.0%) | 44 |
| Raw k20 | 145/163 (89.0%) | 136/163 (83.4%) | 27 |
| Actual API k5 | 163/163 (100%) | 163/163 (100%) | 0 |
| Fixed-prefix k20 | 141/163 (86.5%) | 134/163 (82.2%) | 29 |
| Original + prefixed union | 149/163 (91.4%) | 139/163 (85.3%) | 24 |
| API + source-explicit IDs | 163/163 (100%) | 163/163 (100%) | 0 |

The API adds 63 candidate records across 44 cases; its final pools contain at
most eight candidates. Source-explicit augmentation adds nothing to golden.
The untruncated query union contains 20–37 candidates, mean 24.93. Its small
strict-coverage gain does not justify reporting it as a twenty-candidate arm.

All 174 records in each exported golden arm have operational status `ok`.
Raw k5 has 855 candidate records marked `applied` and 3 `skipped`; raw k20 has
855 `applied` and 2,568 `skipped`. Thus increasing k did not increase the number
of model-scored candidates. Observed median retrieval latency was 135.0 ms for
raw k5, 139.4 ms for raw k20 and 472.7 ms for the full API retrieval step. These
local measurements exclude readiness checks and initial RAG model loading, and
include different work; they are not a controlled reranker speed comparison.

## Dev: 40 inputs retained, 30 positive recall cases

Ten expected-abstention cases remain in each export and are excluded from target
recall. Candidate availability alone cannot establish that those cases abstain.

| Arm | Positive target coverage | Misses |
| --- | ---: | ---: |
| Raw k5 | 21/30 (70.0%) | 9 |
| Raw k20 | 25/30 (83.3%) | 5 |
| Actual API k5 | 28/30 (93.3%) | 2 |
| API + source-explicit IDs | 29/30 (96.7%) | 1 |

The API adds ten candidate records across eight cases. Source-explicit
augmentation makes two further real lookups: ICSA for lowercase `(icsa)` in
`challenge-dev-08`, and UNRATE for the contradictory leading ID in
`challenge-dev-38`. Only the former changes positive recall. BOPGSTB remains
missing in `challenge-dev-22`; the retrieved BOPGTB covers goods alone, whereas
the target includes goods and services. All four dev exports retain 40 `ok`
records. The new arm preserves the old candidate ordering and values; comparisons
must run both the unchanged grounder and Jev on this same new pool while keeping
earlier baseline cohorts intact.

## Blind retrieval coverage, inspected after the final freeze

This section was added on November 4, 2026, after final evaluation ended. It uses
the frozen exports and reference labels only for scoring. This analysis changed
no queries, candidate pools, model prompts, thresholds or code.
All 40 records per arm are retained with operational status `ok`; ten
expected-abstention cases are excluded from positive target-series recall.

| Frozen arm | Positive target coverage | Misses |
| --- | ---: | ---: |
| Raw k5 | 21/30 (70.0%) | 9 |
| Raw k20 | 28/30 (93.3%) | 2 |
| Actual API k5 | 26/30 (86.7%) | 4 |
| API + source-explicit IDs | 27/30 (90.0%) | 3 |

The API adds six candidate records. The source-explicit arm adds GDPC1 for
`challenge-blind-03`, preserving the original pool. Its remaining misses are
NYUR in `challenge-blind-12`, BOPGSTB in `challenge-blind-22`, and both DGS30 and
DGS5 in `challenge-blind-23`. That final export has 170 candidate records marked
`applied` and 13 `skipped`, with no failed/busy/unavailable reranking records.
This is final candidate-availability scoring, not evidence of correct extraction
or correct abstention. The apparent advantage of raw k20 in this split did not
trigger a post-freeze change to the evaluated system.

Final source-explicit export:
`runs/retrieval-blind-api-explicit-k5.json`, SHA-256
`c7ed80edef7988aa37eb57bc1001602ff27243c0a1e471ae336dc9ceefe440c46`.

## Failure modes and the 1,000-series check

The [catalog metadata](../../../configs/fred_catalog.json) explains several
nearby-series substitutions: DGS10 is daily and identically titled WGS10YR is
weekly; M2 is discontinued weekly while M2SL is monthly; PCE measures expenditure
while PCEPI is a price index; CPIAUCSL/CPIAUCNS differ by seasonal adjustment;
BOPGTB excludes services; IC4WSA is a moving average rather than the ICSA weekly
observation. These distinctions remain failures when the exact target is absent.
The coverage artifacts retain each missing target and returned metadata.

All 1,000 existing explicit-ID `:higher` template claims retrieved their expected
ID through the actual service: **1,000 inputs, 1,000 distinct IDs, zero operational
errors, 1,000 exact-ID singleton results, 1,000 reranker `skipped` records**. Median
`/search` latency was 5.91665 ms. This establishes complete index availability and
protected ID lookup, not semantic recall across the catalog or 1,000 successful
neural rerankings. No inspected golden/dev/blind/catalog export contains a `busy`,
`failed` or `unavailable` reranker record; the semantic misses above still count.

## Reproduction and evidence

The isolated service used production source commit
`fceab5bce295de04a3efca221a276cfe4fdb3c6c`, a copied 1,000-series/1,288-chunk index,
encoder revision `914f7f89142e33e77833254d9c9b90c3cef7303b`, trained model
`cross-encoder-16cd8f0835fdc919` and policy `preserve-rules-dollar-basis-v2`.
[RAG_RUNTIME.md](RAG_RUNTIME.md) records exact container/image/volume identities,
full SHA-256 fingerprints, offline mounts and setup/teardown commands.
[retrieval.py](retrieval.py#L103) checks readiness/artifact compatibility, exports
actual result provenance, retains errors and refuses to overwrite output files.

Local evidence, relative to this directory:

- `runs/retrieval-golden-{k5,k20,api-k5,prefixed-k20,api-explicit-k5}.json`
- `runs/retrieval-dev-{k5,k20,api-k5,api-explicit-k5}.json`
- `runs/retrieval-blind-{k5,k20,api-k5,api-explicit-k5}.json`
- `runs/retrieval-catalog-k5.json`
- `runs/retrieval-{golden,dev,catalog}-coverage.json`

Braces above enumerate filenames, not a single file. The original coverage
reports predate source-explicit augmentation and blind scoring; the 29/30 dev
and 27/30 final blind figures are recomputed from their respective new exports
and positive references in `challenge.json`.
`runs/` is ignored local evidence, so these exports are not supplied by a fresh
Git checkout. Reports retain source/input hashes; source-explicit reports also
hash the immutable base export, helper and reviewed phrase registry.

From the repository root in WSL Bash, use fresh output names to repeat a raw
export or extend an existing pool. These commands make local RAG requests, not
Jev calls:

```bash
python.exe experiments/harel/jev-grounding-v2-2026-11-04/retrieval.py \
  --input experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-input-golden.json \
  --top-k 20 \
  --output experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-golden-k20-repeat.json

python.exe experiments/harel/jev-grounding-v2-2026-11-04/retrieval.py \
  --augment-export experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-dev-api-k5.json \
  --output experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-dev-api-explicit-k5-repeat.json
```
