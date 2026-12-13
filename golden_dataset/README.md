# Golden claim dataset

**MS4 discussion data is separate:** [acceptance candidate v1](discussions/acceptance-v1/README.md)
contains 40 new synthetic discussions and proposed labels, frozen before model
execution. Independent human review and empirical factual labeling remain pending.
Do not use those inputs/annotations for training, prompts or UI examples. The
single-claim development regressions documented below retain their original scope.

This is reused, team-authored **single-claim development regression data**. It
is not independent argument-extraction evaluation or an ERE training dataset.
The [MS3 draft](../docs/milestones/ms3/PLAN_ms3_v2.md) proposes separate datasets
for those tasks while retaining these regressions. The October 18 integration
report records 163/174; the [October 20 command check](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/README.md#historical-command-check-october-20-2026)
records a later 159/174 with four provider errors. Keep these dated runs distinct.

| File | What it is |
| --- | --- |
| `golden_claims.jsonl` | The dataset: `id`, `claim`, `label` (`SUPPORTED`, `REFUTED`, `NO_CONCLUSION`, `OUT_OF_SCOPE`). |
| `checks.jsonl` | How each claim (same `id`) is checked: series, periods, and comparison. |
| [`verify_claims.py`](verify_claims.py) | Checks every claim and writes its label; its docstring states all rules. |
| [`test_application.py`](test_application.py) | Unchanged sentences through the explicit historical MS2 API/parser/retrieval references and shared current verifier, with recorded real observations and mocked external HTTP transports; not the production Jev pipeline. |
| [`integration-report-2026-10-18.md`](integration-report-2026-10-18.md) | Staged integration, test results, live evaluation and remaining coverage gaps. |
| `evidence/grounding-observations-2026-10-18.json` | Label-free real FRED observations for offline application regression; never a runtime fallback. |

Every single-claim numerical label described below is computed from the series in our Chroma database (the pinned catalog
`configs/fred_catalog.json`, which ingestion indexes) and observations fetched from FRED (D14);
none is written by hand. **The following command rewrites dataset labels.** Use
it only for an intentional provider revalidation, separately from application
evaluation, and review any resulting diff as a new dataset version. It needs
`FRED_API_KEY` and reports changed labels:

```
uv run --no-project python -m golden_dataset.verify_claims
```

It needs only the Python standard library. Tests:
`uv run --no-project --with pytest python -m pytest tests/unit/test_golden_dataset.py`.

Application regression (uses the API's existing locked environment):

```powershell
uv run --project services/api --locked python -m pytest golden_dataset/test_application.py -q
```

This checks all 174 original sentences. The 163 supported/refuted/missing-evidence
cases must match their frozen labels. The 11 outside-catalog examples explicitly
assert the historical parser's clarification behavior; those test passes do **not** count as
correct `OUT_OF_SCOPE` predictions in the accuracy report. Additional tests reject
causal, vintage, negated and unreviewed geographic claims. The API test Docker
target runs this file in CI. Neither the production image nor inference imports
the dataset, answer checks or recorded fixture.
Since November 4, these regressions use `tests/reference/` to preserve the MS2
comparison. Their passing counts and the October live scores are not Jev
argument-extraction accuracy.

## Evaluate the live application without changing labels

From the repository root, with the local unauthenticated stack and active trained
reranker ready:

```powershell
python -m scripts.evaluate_golden --reference-date 2026-10-18 --output artifacts\golden-evaluation.json
```

This sends every original sentence to the web proxy's analysis endpoint and
compares its result with the existing dataset label. It does not pass check
specifications to the application, normalize wording, retrain or rewrite labels.
The report preserves every response and counts all claims, including errors, in
the accuracy denominator. Existing output files are never overwritten.

Only `in_scope` + `INSUFFICIENT_EVIDENCE` maps to `NO_CONCLUSION`.
Interpretation abstentions (`ambiguous` or `not_verifiable`, with no verdict)
are separate `ABSTAIN` outcomes, not automatic correct missing-evidence labels.
Decided accuracy is undefined when the application decides no claims.
This measures the full raw-text pipeline, not reranker ranking accuracy.
The command now reaches the Jev argument pipeline, so a new run is not an exact
replay of the October parser implementation. The evaluator sends no Firebase
authorization header and requires an active ready reranker; the November 11
authenticated cloud deployment with `RERANKER_MODE=off` does not meet those
prerequisites.

The report pins input hashes, the reference date, code/evaluator identities and
before/after model/index readiness. Labels are frozen for comparison, not freshly
revalidated against provider revisions. `verify_claims.py` is a different,
label-writing operation; do not run it as part of this frozen-label evaluation.
Team-authored/reused claims and a joint label review do not form an untouched
independent benchmark.

## Separate argument extraction golden set

The new [argument golden set v1](arguments/README.md) contains 50 agent-authored
examples of multi-statement extraction and asserted reasoning links. Its semantic
annotations are not computed from FRED, have not been independently reviewed, and
do not replace these single-claim regressions.

## Labels

| Label | Contract (`eligibility`, `verdict`) | Meaning |
| --- | --- | --- |
| `SUPPORTED` / `REFUTED` | `in_scope`, same verdict | Every reading of the claim gives this verdict. |
| `NO_CONCLUSION` | `in_scope`, `INSUFFICIENT_EVIDENCE` | Missing or unpublished data, or a percentage change from a negative baseline. |
| `OUT_OF_SCOPE` | `out_of_scope`, `null` | The claim's series is not in the catalog. |

## Writing a check

A side is `[series ID, period]`; `a` is the reference side, `b` the side the claim is about.

```json
{"id": "...", "kind": "compare", "op": "higher", "readings": [{"a": ["UNRATE", "2007-10"], "b": ["UNRATE", "2009-10"]}]}
{"id": "...", "kind": "value", "cmp": "about", "quantity": "34", "readings": [{"at": ["GFDEBTN", "2023Q4"], "scale": "1000000"}]}
{"id": "...", "kind": "change", "direction": "fell", "cmp": "more", "quantity": "20", "readings": [{"a": ["PAYEMS", "2020-03"], "b": ["PAYEMS", "2020-04"], "measure": "abs", "scale": "1000"}]}
{"id": "...", "kind": "outside_catalog", "absent": ["VTUR"], "absent_titles": [["Vermont"]]}
```

- `op`: `higher` (b > a), `lower`, `same`. `cmp`: `about`, `above`, `below`, `equal` for a value;
  `about`, `more`, `less` for a change. `measure`: `pp`, `pct`, or `abs` (with `scale`).
- `transform`: `level` (default) or `yoy_pct`. `scale`: series units per claim unit.
- `convert`: a factor for `a` that declares two series' units comparable.
- `expect`: what the claim is meant to test, `decided` (default) or a reason code such as
  `MISSING_OBSERVATIONS`; verification stops if the result disagrees.
- `note`: optional explanation (revisions, licensing windows).

Word conventions used by the checks:

- "unemployment": UNRATE. "jobs" / "payrolls": PAYEMS.
- "inflation": year-over-year change of headline CPI, read both seasonally adjusted (CPIAUCSL)
  and unadjusted (CPIAUCNS); "core inflation" likewise with CPILFESL / CPILFENS.
  "Consumer prices" (a level or a change) uses the same two CPI series.
- "home prices": Case-Shiller national index, seasonally adjusted and unadjusted.
- "oil": WTI and Brent. "mortgage rates": the 30-year fixed average (MORTGAGE30US).
- "the federal funds rate": FEDFUNDS for a month, DFF for a day.
- "the national debt" / "total public debt": GFDEBTN. A deficit is a negative FYFSD or
  BOPGSTB value, so "a larger deficit" is a lower value.
- A change stated in "%" on a series in percent is read both as percentage points and as percent.

## Before use

- Freeze the existing labels when reporting application evaluation, and disclose their
  verification date and possible provider revisions. Any fresh label revalidation is
  a separate, reviewed dataset-version change, not part of scoring the application.
  Provider coverage windows can also expire; record unavailable observations or
  provider errors explicitly instead of silently changing labels or dropping cases.
- All claims are team-authored; this is not the natural-claim set of REQ-ML-005.
- Claims that share observations should stay in the same split (REQ-ML-003).
