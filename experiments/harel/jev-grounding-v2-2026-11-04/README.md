# Jev grounding follow-up — November 4, 2026

The tested solution is **actual catalog retrieval → existing grounder → validated
Jev fallback**. It preserves existing correct interpretations and adds coverage
on new wording. Jev alone is not ready to replace the complete grounder.
This remains an isolated experiment: no application code, contracts, plan,
production lockfiles or runtime routing were changed.

| Full-representation cohort | Existing grounder | Jev extraction + guards | Grounder + Jev fallback |
| --- | ---: | ---: | ---: |
| Existing golden cases, reused during development | 173/174 | 90/174 | 173/174 |
| New synthetic development cases | 22/40 | 33/40 | 37/40 |
| Reserved synthetic cases, sharing development wording patterns | 20/40 | 33/40 | 37/40 |
| One existing explicit-ID template per catalog series | 995/1,000 | 736/1,000 | 995/1,000 |

These count **exact interpretation**, including safe abstention where required,
not whether an economic assertion is true. Every row uses identical candidate
contexts for its compared methods. The hybrid has zero regressions on
baseline-correct cases and zero newly accepted unsupported cases in these cohorts.
It adds 17 correct interpretations on the reserved set. The development gain is
13 Jev interpretations plus two explicitly attributed deterministic guards.

The catalog row is an availability/compatibility test, not a test of arbitrary
natural wording for every series. All 1,000 IDs were retrieved; five templates
request future observations relative to the fixed `2026-10-18` reference date.
Their frozen labels remain unchanged, and both baseline and hybrid abstain.
The other 995 historical cases remain correct. One golden mismatch preserves the
existing parser's two CPI alternatives where the reference lists only one.
The policy was frozen before evaluating the reserved cases. They vary series,
dates and claim families but reuse sentence patterns from development; this is
limited synthetic transfer evidence, not independent human-language evaluation.

The separate, narrow fixed-three-series diagnostic now scores **30/30 original
cases and 30/30 paraphrases**, versus the first experiment's Jev 24/30 and 23/30.
The current grounder scored 30/30 and 12/30 there. This is a tuned development
result for six slots, with deterministic unit guards; it does not establish
equivalent performance on the full representation above.

See [evaluation and remaining failures](EVALUATION.md),
[retrieval measurements](RETRIEVAL_FINDINGS.md), the
[pre-run hypotheses](HYPOTHESES.md) and [final policy freeze](final-freeze.json).
The [first experiment](../jev-grounding-2026-11-04/README.md) remains unchanged.

## What changed in the experiment

1. **Make model questions atomic.** Ask separately about operation, numeric
   amount, unit meaning and unsupported assertions. Relative percent change is
   valid for a count or index; native-unit compatibility belongs in deterministic
   code. The initial prompt revisions and their failures remain in the evidence.
2. **Let Jev interpret dates and amounts.** The full adapter asks typed questions
   for year/month/quarter/day, period roles, quantity and units. It handles written
   numbers such as “two hundred thousand.” Python enumerates representable source
   number spans, normalizes exact decimals, performs calendar arithmetic and
   validates the result. It no longer requires regex-recognized dates as its only
   date options. Source date/unit spans are best-effort provenance, not proof that
   the interpretation is correct. No separate ChatGPT or other generative provider
   was called; only Jev credentials were configured.
3. **Retrieve actual candidates across the catalog.** Run the existing Chroma
   index, EmbeddingGemma encoder and trained cross-encoder. Compare raw top-5,
   top-20 and the actual API's parser-assisted exact-ID additions. Preserve literal
   source IDs with additional actual indexed lookups where necessary. The model
   sees retrieved definitions, units, frequency, geography and seasonal adjustment,
   rather than a fixed UNRATE/PAYEMS/CPI list. Candidate pools can exceed five.
4. **Preserve the native calculation representation.** The broad adapter emits
   the existing `ClaimSpec` / `VerificationCheck` shape: periods, transformations,
   alternative series, comparisons, levels, amounts, scales and rounding semantics.
   Unsupported or uncertain combinations abstain. A narrow six-slot match is not
   used as the full grounder's score.
5. **Keep the stronger existing behavior.** `hybrid.py` preserves a valid native
   baseline claim unchanged. Explicit source-ID substitutions and incompatible
   units are labeled deterministic guard abstentions. Only a baseline abstention
   permits Jev fallback. Provider/schema failures remain errors. Selection never
   receives gold answers, case IDs or correctness flags.

The hybrid results are **offline replay of separately measured real outputs**,
not a deployed endpoint or measured end-to-end hybrid latency. All Jev-only cases
were actually sent to the provider, including the 1,000 catalog cases. A deployed
fallback could avoid most of those calls, but that saving was not measured here.
The experiment's hybrid imports evaluation validators; production integration
would need a separate reviewed implementation.

## One observed example

Reserved input `challenge-blind-03`:

> In the fourth quarter of 2021, U.S. real gross domestic product (GDPC1) was higher than in the third quarter of 2021.

The current grounder abstained on this wording. Jev selected `GDPC1`, read the
first-mentioned period as `2021Q4` and the second as `2021Q3`, and identified the
first as the comparison target. The adapter preserved that direction and emitted:

```json
{
  "kind": "compare",
  "left": {"series": ["GDPC1"], "transform": "level", "magnitude": false, "daily": null},
  "right": null,
  "periods": ["2021Q3", "2021Q4"],
  "operator": "higher",
  "quantity": null,
  "measure": "absolute",
  "scale": "1",
  "direction": 1
}
```

Calendar validation maps those quarters to the published observation dates
`2021-07-01` and `2021-10-01`. This test establishes the intended calculation;
it does not fetch observations or decide whether the claim is true. The complete
request, probabilities and native claim are retained in the evidence archive.

## Files and reproducibility

| File | Purpose |
| --- | --- |
| [atomic.py](atomic.py) | Narrow prompt/guard control using the original literal candidates |
| [model_extraction.py](model_extraction.py) | Typed temporal components and source quantity extraction |
| [semantic.py](semantic.py) | Full interpretation questions and native-claim assembly |
| [retrieval.py](retrieval.py), [explicit_ids.py](explicit_ids.py) | Real retrieval export and conservative source-ID preservation |
| [baseline.py](baseline.py), [hybrid.py](hybrid.py) | Unchanged production grounder adapter and separately attributed fallback replay |
| [dataset.py](dataset.py), [score_results.py](score_results.py) | Frozen inputs, full-semantics scoring and validation |
| [challenge.json](challenge.json) | 80 frozen synthetic cases; 40 development and 40 reserved claim families, with shared wording patterns |
| [runner.py](runner.py) | Bounded live calls; immutable source/protocol/request snapshots; no automatic retries |
| [evidence.py](evidence.py) | Compact evidence packaging and offline integrity verification |
| [RAG_RUNTIME.md](RAG_RUNTIME.md) | Exact isolated-container setup, artifact identities and teardown |

The compact [comparison summary](results/comparison-summary.json) retains every
run, including failed hypotheses. The [evidence archive](results/evidence.zip)
contains full raw typed responses, exact requests, case references, retrieval and
baseline exports, scores and frozen source snapshots. Its
[manifest](results/evidence-manifest.json) records the archive hash; its internal
manifest records each member's hash. `runs/` is ignored scratch storage, so the
archive is the portable evidence. JSON compaction changes whitespace only.
The follow-up made 1,728 actual Jev calls across all attempts, with no provider
errors. Known input tokens imply an estimated $1.55 at the documented input price;
this is not an invoice. The summary reports each run's usage and API latency
separately from retrieval and offline replay.

The measured SDK is `typesafe-sdk==0.7.5`, model `jev-1.14.0`. The experiment
uses a separate locked Python environment because the SDK and production
contracts require different Pydantic versions. Do not install its dependencies
into the production environment. The commands below use this checkout's Windows
executables from WSL; on Linux use `uv` and `python` in their place.

From the repository root:

```bash
jev_experiment=experiments/harel/jev-grounding-v2-2026-11-04
uv.exe sync --project "$jev_experiment" --locked --link-mode copy

# SDK-side offline checks: extraction, source roles, units and guarded assembly.
uv.exe run --project "$jev_experiment" --locked --link-mode copy python -m pytest \
  "$jev_experiment/test_model_extraction.py" "$jev_experiment/test_atomic.py" \
  "$jev_experiment/test_semantic.py" -q

# Production-contract-side offline checks: semantic scoring and fallback parity.
uv.exe run --project ml --locked python -m pytest \
  "$jev_experiment/test_dataset.py" "$jev_experiment/test_score_results.py" \
  "$jev_experiment/test_hybrid.py" "$jev_experiment/test_explicit_ids.py" -q

# Evidence integrity and packaging checks, without credentials or services.
python3 -B -m unittest discover -s "$jev_experiment" -p test_evidence.py
python3 -B "$jev_experiment/evidence.py" --verify "$jev_experiment/results/evidence.zip"
```

The offline suites above passed **115 tests**. Production source and the first
experiment's frozen inputs/adapter/lock hashes remain unchanged. The isolated
RAG containers have been removed; their copied volumes and the original local
containers/artifacts were preserved.

To repeat a live extraction run from a clean checkout, verify and extract the
archive into a separate input directory. These frozen contexts need no running
RAG service. Fresh retrieval instead requires the setup in `RAG_RUNTIME.md`.
Keep original runs immutable and use a fresh output directory:

```bash
jev_evidence="$jev_experiment/runs/replay-inputs"
python3 -B "$jev_experiment/evidence.py" --verify "$jev_experiment/results/evidence.zip"
python3 -m zipfile -e "$jev_experiment/results/evidence.zip" "$jev_evidence"

uv.exe run --project "$jev_experiment" --locked --link-mode copy python \
  "$jev_experiment/runner.py" --adapter semantic \
  --cases "$jev_evidence/runs/cases-dev.json" \
  --retrieval "$jev_evidence/runs/retrieval-dev-api-explicit-k5.json" \
  --directory "$jev_experiment/runs/repeat-dev" --workers 2
```

This reads `JEV_API_KEY` from the root `.env` without persisting the credential.
The runner pins the model, stops queued calls after fatal authentication/rate-limit
statuses, and retains failed requests in the denominator. The reserved cohort is
now exposed and must not be reused as a fresh held-out set for further tuning.

## Limits and next experiment

Pure Jev still abstains too often on native distinctions such as alternative
definitions, transformed inflation and some cross-series comparisons. Raw
retrieval also misses valid definitions: adding more candidates helps but does
not guarantee completeness. The current API's parser helps fill that gap; it
must not be described as a model-only retrieval solution. Exact-ID lookup across
all 1,000 series does not establish robust free-text retrieval across all of them.

The extraction grammar is bounded: finite year choices, source-token limits,
reviewed number/unit conversions, and supported observation calendars. Basis-point
rounding, arbitrary physical conversions and several weekly-range readings remain
unsupported. This work does not evaluate forecasting, ASPIC reasoning, multi-claim
causal arguments, FRED factual verification, cloud deployment or production load.

The next useful experiment is independent human-authored wording across a
stratified set of catalog definitions, including retrieval misses and unsupported
claims. Measure the actual sequential fallback end to end before considering
integration. Any stronger generative extractor should be a separately measured
arm with its own credential, schema validation, cost and failure handling.

Official references used for the implementation:
[System One API](https://docs.typesafe.ai/api/system-one),
[date extraction](https://docs.typesafe.ai/cookbooks/date_extraction_cookbook),
[pre-parsed value extraction](https://docs.typesafe.ai/cookbooks/pre_parsed_value_extraction_cookbook)
and [models](https://docs.typesafe.ai/models).
