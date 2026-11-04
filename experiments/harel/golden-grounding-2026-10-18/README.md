# Golden grounding experiment — October 18, 2026

> **Historical standalone experiment, followed by production integration.** The reviewed compositional capabilities were subsequently [integrated into the application](../../../golden_dataset/integration-report-2026-10-18.md). Statements below about what the current production verifier cannot express refer to the experiment's starting point. Preserve the sandbox's 163/174 label result and 162/174 strict interpretation result separately from the later production run; neither is an independent generalization benchmark.

**Goal achieved in the sandbox: 163/174 original golden claims match their frozen labels (93.68%).** A stricter post-inference audit finds **162/174 (93.10%)** have both the right label and the complete reviewed interpretation. No production files, labels, check specifications, model weights, runtime settings, or services were changed. Nothing in the application imports this directory.

This is a **golden-text-informed development experiment**, not a new independent accuracy benchmark. The topic lexicon and grammar were developed while examining these claims, and failures were used to revise the prototype. Inference never receives claim IDs, expected labels, `checks.jsonl`, or an ID-to-answer table. This distinction prevents answer lookup; it does **not** remove development-set bias.

## Compared approaches

All exact label scores keep all 174 claims in the denominator, including abstentions and errors.

| Approach | Correct / 174 | Exact label agreement | Interpretation |
| --- | ---: | ---: | --- |
| Archived production run with active MiniLM reranker | 1 | 0.57% | Martin's unchanged saved HTTP evaluation; not a fresh production rerun |
| Expanded domain names and comparison grammar only | 61 | 35.06% | Same experiment resolver; enables only same-series level comparisons |
| Compositional grounding plus extended deterministic verification | 163 | **93.68%** | Final standalone experimental path using real FRED snapshots |
| Same final path, also requiring every reviewed interpretation to match | 162 | **93.10%** | Strict post-inference field audit; not a separate prediction system |

Final first-20 result: **20/20**. Final breakdown: **75/75 SUPPORTED**, **70/70 REFUTED**, **18/18 NO_CONCLUSION**, **0/11 OUT_OF_SCOPE**. The last 11 return `ABSTAIN`, which is deliberately counted wrong against `OUT_OF_SCOPE`. No HTTP/provider failures were reclassified as missing evidence, and no incorrect decided verdicts occurred in the final golden run.

The first live experiment scored 153/174 and contained three wrong decided verdicts. Those results are preserved in `01-compositional-live.json`. Review found reversed date roles in alternative comparatives and a GDP growth threshold incorrectly reduced to a positive-growth check. The first field audit also caught coincidentally correct labels with the wrong breakeven threshold and an incorrect inflation interpretation. The revised code was re-evaluated over every original sentence; earlier evidence was not overwritten.

## What the successful path actually does

1. Receives only the original claim text.
2. Resolves metric phrases against a small explicit domain lexicon and the pinned 1,000-series catalog. Longer phrases win over generic substrings; exact catalog IDs are recognized too.
3. Separately extracts periods, comparison direction, threshold/amount, units, and transformations. Supported examples include `between ... and ...`, shared years, quarters, fiscal years, weekly observation dates, and dates presented in reverse reference order.
4. Builds an experimental structured specification. Supports same-series comparisons, cross-series comparisons, levels/thresholds, absolute changes, percentage points, relative changes, and monthly year-over-year inflation.
5. Retrieves real observations from FRED, once per series, and stores the provider response in an ignored local cache. Later cases/replays use those same acquired observations.
6. Computes the result with `Decimal`, with exact dates, explicit scales, signed deficits, strict inequalities, rounding intervals, and positive-baseline guards. Alternative CPI/home-price readings must agree. Ambiguous percent changes of percentage-valued rates retain relative-percent and percentage-point readings.

**This path does not call the production `/analyze` endpoint, the production grounder/verifier, or the trained reranker.** It is an experimental alternative interpretation/verification pipeline, not proof that the deployed application is fixed. It uses no LLM, LLM API key, trained verdict classifier, or new model training. Its only remote evidence dependency is FRED; the separate retrieval study calls the existing local RAG service.

The current production verifier cannot express all these experimental operations. Integrating only the parser would therefore not reproduce the 93.68% result.

## Real evidence and reproducibility

Experiments used Python **3.13.5** and the pinned project catalog. The final run uses **80 genuine FRED series snapshots**, acquired on October 18, 2026 between approximately **16:33 and 16:37 UTC**. No existing experiment's old observations were substituted for fresh acquisition. The first run fetched its series freshly; subsequent revisions fetched newly needed series and replayed the existing snapshot cache.

Each run report includes original sentences, specifications, predictions, calculations, exact observations used, source URLs, acquisition times, provider realtime intervals, dataset/catalog/source hashes, and a hash manifest for the full local snapshots. Raw caches stay out of Git; relevant used observations are retained in the report. The baseline report is referenced by path and SHA-256, without modification. Golden labels remain frozen rather than being rewritten to match today's observations.

From the repository root:

```powershell
# Pure standard-library project; Python 3.13, no packages to download.
uv lock --check --project experiments/harel/golden-grounding-2026-10-18
uv run --project experiments/harel/golden-grounding-2026-10-18 --locked python experiments/harel/golden-grounding-2026-10-18/run.py --output results/new-replay.json

# New provider acquisition instead of cache replay. FRED_API_KEY is read from
# the process environment, or from the repository .env without printing it.
uv run --project experiments/harel/golden-grounding-2026-10-18 --locked python experiments/harel/golden-grounding-2026-10-18/run.py --refresh --output results/new-live.json

# Offline semantic/arithmetic regression checks.
uv run --project experiments/harel/golden-grounding-2026-10-18 --locked python -m unittest discover -s experiments/harel/golden-grounding-2026-10-18 -p test_experiment.py -v

# Compare interpreted fields to gold specifications AFTER inference.
uv run --project experiments/harel/golden-grounding-2026-10-18 --locked python experiments/harel/golden-grounding-2026-10-18/audit.py results/new-replay.json --output results/new-audit.json
```

Existing reports are never overwritten. Refreshing the ignored cache changes its hashes and may change observations under FRED revisions; existing report slices remain the record of the earlier run. Neither this experiment nor the API establishes historical first-release values.

## Retrieval alternatives tested separately

`retrieval_probe.py` issued **266 real HTTP searches** against the running local RAG service: top five and top 20 for **133 claims with one unique target series**. Targets from the reviewed checks are used only to score candidate sets after searches, not to construct the queries. The service reported the active checkpoint `cross-encoder-16cd8f0835fdc919` under `preserve-rules-dollar-basis-v2` before and after the study.

| Candidate approach | Top-1 | Recall@5 | Recall across returned pool |
| --- | ---: | ---: | ---: |
| Existing RAG, five candidates | 54.89% | 74.44% | 74.44% |
| Existing RAG, 20 candidates | 54.89% | 74.44% | 90.98% |
| Domain lexicon candidates followed by RAG's 20 | 96.24% | 100% | 100% |

The live reranker scores at most five candidates; requesting 20 does **not** mean all 20 are reranked. Fusion is a candidate experiment, not an automatic safe-selection policy. The lexicon was informed by golden wording, so its perfect development recall does not establish generalization to new metrics or arbitrary user language. These are retrieval scores, not factual verification scores. They are separate from the standalone 174-claim experiment above.

## Verification beyond the score

- **20 offline test methods pass**, including 72 generated date/value/operator combinations within one test method. These tests use synthetic observations, with strict thresholds, ambiguity agreement, missing dates, negative/zero baselines, unit-aware changes, survey versus realized inflation, provider failure, signed deficits, and unsupported negation checks.
- **24 additional real-observation diagnostics pass**, changing dates, comparison direction, and thresholds across six topics. Expected results are computed directly from FRED values, separately from parser output. They are controlled generated regression cases, not independent naturally sampled user claims.
- The final field audit matches all reviewed alternatives for **162** claims. One additional correct label, `cpi-oct-2025`, retains an extra non-seasonally-adjusted CPI reading beyond the single seasonally adjusted reading specified by the golden check. Both readings are missing, so its label remains `NO_CONCLUSION`; strict interpretation equality is correctly false.
- Production source, catalog, golden text, labels, and checks remain unchanged. Source/evidence hashes from the final run were rechecked against disk.
- All 15 integrity/reproducibility checks in [validation.json](results/validation.json) passed under the isolated locked uv environment, including score recomputation, unchanged inputs, stable retrieval identity, snapshot hashes and the 20 offline tests.

## Remaining limitations and integration decision

The 11 outside-catalog claims abstain because failing to resolve a phrase is not proof of catalog absence. A proper coverage decision needs its own reviewed catalog search/absence policy. Do not map every unknown phrase to `OUT_OF_SCOPE` just to improve the score.

The lexicon covers this experiment's economic topics, not natural-language access to all 1,000 series. It assumes conventional U.S. definitions for unqualified U.S. economic topics, and has bounded guards for the unreviewed geographies/demographics encountered in development. These are not a general geographic or demographic parser. Negation, hedging, unsupported qualifiers, arbitrary prose and complex conjunctions need broader validation. The experiment does not implement relative-date handling; the existing production time resolver remains the place to preserve that functionality during any integration.

This is a separate experimental schema and verifier, with some deliberately reviewed conversions and comparison policies. Production contracts, evidence/provenance validation, errors, client mapping, and frontend rendering would need explicit work. In particular, multi-series unit compatibility and ambiguity policies need review before widening them beyond these topics. This score cannot be used to claim 93.68% production accuracy or 93.68% accuracy on unseen claims.

Recommended next discussion: integrate auditable metric resolution and compositional comparison parsing first; preserve production evidence validation and reference-time handling; then add the new deterministic operation families deliberately. Evaluate fresh human-written claims before enabling automatic selection. Keep `ABSTAIN` distinct from proven `OUT_OF_SCOPE` and missing observations.

## Files

| File | Responsibility |
| --- | --- |
| `metrics.json` | Explicit topic vocabulary and metric/transform policies; contains no claim IDs, dates, amounts or verdicts |
| `grounding.py` | Text-only experimental parser and structured specifications |
| `evidence.py` | Real FRED snapshots and extended deterministic arithmetic |
| `run.py` | Inference first, labels/scoring afterwards; comparison-only ablation |
| `audit.py` | Post-inference series/date/operation/quantity/alternative-reading comparison |
| `retrieval_probe.py` | Existing RAG versus larger candidate pool and lexicon fusion |
| `diagnostics.py` | Additional generated claims with real observed values |
| `test_experiment.py` | Offline semantic/arithmetic/safety regression checks |
| `validate.py` | Recorded score, original-case order, source/snapshot integrity, uv lock and test checks |
| `pyproject.toml`, `uv.lock` | Isolated dependency-free Python 3.13 project |
| `results/` | Preserved run reports, field audits, retrieval study, and diagnostics |
| `cache/` | Ignored local real provider snapshots; no credentials |

Start review with [the final report](results/03-verified-replay.json), [strict interpretation audit](results/03-interpretation-audit.json), [retrieval comparison](results/retrieval-probe.json), and [new real-observation diagnostics](results/real-observation-diagnostics.json).
