# Active RAG reranking and classifier retirement

October 18, 2026. Authorized by Harel; this report does not imply Martin/Pam
sign-off, independent human evaluation or milestone submission.

The application now uses the trained MiniLM cross-encoder to reorder candidates
inside RAG. The logistic-regression series selector and decision-tree verdict
classifier are removed. The frozen embedding encoder, deterministic grammar,
reference clock, observation client and verifier remain. See
[D22](../../decisions/D22-active-reranking-and-model-retirement.md).

## Behavior and boundaries

- Default `active` mode scores up to five original query/document pairs. Exact
  IDs and reviewed aliases retain priority; ties and the tail are stable.
- Runtime policy `preserve-rules-dollar-basis-v2` additionally respects explicit
  real/nominal dollar wording when both types of dollar units occur among the
  candidates. It neither guesses unknown units nor removes candidates.
- Documents, metadata and original cosine distances are preserved. Separate
  `reranking` provenance reports status, model/policy versions, logit and ranks.
- An unavailable checkpoint, scoring error or exhausted two-second lock wait
  preserves the original order. Status and API warnings disclose fallback.
  Inference itself has no hard cancellation deadline.
- Grounding never selects a series merely because it ranks first. Unreviewed
  wording remains unresolved. MiniLM never supplies a truth verdict.
- `shadow` compares without applying ordering; `off` is rollback. Neither requires
  re-embedding. Fresh checkouts without weights explicitly fall back to retrieval.

The checkpoint remains `cross-encoder-16cd8f0835fdc919`, weights SHA-256
`16cd8f0835fdc919b524a122e1f21f6a5a22aac4a68bcd8870e50b5defa31bd8`.
Its immutable manifest records the original `preserve-rule-matches-v1` evaluation
policy; the runtime v2 policy is separately identified. No weights were retrained.

Contract v0.7.0 removes `ClaimResult.verdict_model` and `trained_model` grounding.
The API no longer mounts artifacts or reads the old model path settings. Envelope
`model_version` identifies a reranker applied to the candidate list or is null;
`grounding.version` remains the parser version. The frontend displays separate
ranking diagnostics under provenance. Discussion/screenshot demos are retained.

## Before and after validation

The preserved pre-removal baseline is `60acff1`, including the live model-role
audit and fresh ranking recheck. Local evidence is under ignored
`artifacts/reranker-validation/`. The compact tracked
[release evidence](evidence/reranker-active.json) records counts and metrics.

| Check | Before | After |
|---|---:|---:|
| API, contracts, parser, verifier and integration | 3,260 passed | 3,216 passed |
| RAG offline suite | 61 passed, 2 checkpoint checks skipped | 78 passed, 2 checkpoint checks skipped |
| ML/export tests | 5 passed | 3 passed |
| Frontend unit/render tests plus contract/format/lint/types/build | 65 passed | 66 passed |
| Pinned desktop/mobile browser workflows and visual references | 16 passed | 16 passed |
| Isolated real browser/Nginx/API smoke with synthetic external sources | 1 passed | 1 passed |
| Real CPU checkpoint with networking disabled | Earlier shadow parity retained | 2 passed: three parity cases and 224 frozen evaluations |

Lower API/ML counts reflect removal of tests for retired models and addition of
new ranking/provenance checks. Deterministic calculation coverage remains.
The initial frontend baseline failed formatting because of Windows line endings;
normalizing them restored the unchanged baseline. `apps/web/**` now checks out
with LF on all platforms. Native Windows Node also hit a libuv assertion; the
pinned Linux container completed the full check reliably.

The prior published CI security run failed on `libexpat` 2.8.5-r0
(`CVE-2026-77214`). The pinned Nginx image now installs the fixed Alpine package
2.9.0-r0 and returns to UID 101. Its shipped-image scan reports zero high/critical
findings. npm has zero unexcepted high/critical findings; the pre-existing
build-only braces advisory exception remains unchanged, expiring November 16.

Actual live verification after replacing the three containers checked:

- 279 HTTP rankings against the evaluated checkpoint/policy, preserving all
  candidate contents; every ordering matched.
- Ten claim analyses through Nginx/API/Chroma/FRED retained the pre-removal
  interpretation, evidence, calculation and verdict. Expected schema, model,
  grounding and reranking provenance changes were excluded from comparison.
- Twelve concurrent searches, concurrency four: all applied reranking, none
  fell back or failed. Missing weights/errors/contention are tested separately.
- Twelve live calculation/abstention cases, including percent change, annual
  means and year-over-year comparisons, checked against rational arithmetic.
- Nine relative-date/Treasury/frequency-abstention checks using actual FRED responses.
- Five opt-in live tests: all 1,000 exact-ID lookups, three raw semantic searches,
  and the end-to-end smoke (13 comparisons, six amount claims, three abstentions).

The old learned-only phrase "U.S. overall civilian jobless rate increased from
May 2024 to June 2024" now needs clarification and fetches no observations.
Exact UNRATE and reviewed unemployment aliases still work. This intentional
coverage loss is documented rather than hidden by automatic top-result selection.

## Ranking recheck

All rows use real retrieved FRED metadata and actual frozen MiniLM inference.
The baseline candidate sets were captured before activating reranking.

| Evaluation group | n | Retrieval top-1 correct | Previous policy | New policy |
|---|---:|---:|---:|---:|
| Agent-authored challenge | 72 | 31 | 45 | 45 |
| Team-authored golden | 131 | 64 | 72 | 72 |
| Official excerpts | 21 | 8 | 7 | 7 |
| Same official excerpts with context | 21 | 9 | 8 | 8 |
| New agent-authored diagnostics | 28 | 17 | 21 | 24 |
| Exact ID / reviewed alias controls | 6 | 6 | 6 | 6 |

The guard fixes all three newly observed real-to-nominal regressions: GDPC1/GDP,
RRSFS/RSAFS and PCEC96/PCE. The new diagnostic group now has seven fixes and zero
regressions against retrieval. Recall@5 is unchanged because membership is unchanged.
Median live search latency was 129.62 ms in this local run, including retrieval
and inference; it is not a deployment capacity guarantee.

These are reused evaluations. The 28 diagnostics informed the guard and are now
development cases, not untouched holdout data. Official/context rows reuse the
same releases and must not be pooled as independent observations. Official prose
still performs slightly worse with MiniLM; no claim of universal improvement or
verdict-accuracy improvement is supported. Human-reviewed independent evaluation
and broader wording coverage remain future work.

## Operation and reproduction

Follow [checkpoint export/startup/rollback](../../../services/rag_api/README.md#candidate-reranker)
and the [test guide](../../../tests/README.md). To repeat the diagnostic comparison,
first set RAG to `off` or `shadow`, then run the experiment's `rag_recheck.py` with
a new output directory; it refuses already-active candidates. Enable `active`,
recreate only RAG, and verify HTTP parity:

```powershell
python scripts/smoke_reranker_active.py --evaluation experiments/harel/semantic-grounding-2026-10/runs/rag-policy-v2-2026-10-18 --output artifacts/active-reranker-new.json
```

The run directory is generated locally, not bundled with a fresh checkout.
`--baseline artifacts/reranker-validation/retirement-before.json` additionally
compares against the preserved ten pre-retirement live analyses. Preserve prior
reports by choosing new output filenames. Old classifier reproduction uses
[the separate baseline checkout](../../research/retired-models.md).
