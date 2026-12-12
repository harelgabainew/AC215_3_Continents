# Golden grounding integration — October 18, 2026

**Historical MS2 evidence.** The results and commands below describe the
October 18 deterministic-parser implementation, not today's Jev argument path.
Since November 4, `golden_dataset/test_application.py` uses explicit
`tests/reference/` copies for that historical regression. For current commands
and evaluation prerequisites, use the [dataset guide](README.md).

**The integrated production path scored 163/174 exact label matches (93.68%)**, including **20/20 of the first 20**. The complete live run submitted every original sentence through **web proxy → FastAPI → real RAG/MiniLM → FRED → deterministic verification**. No experiment imports, answer specifications, rewritten claims, replay fixtures or expected labels were supplied to inference.

This report records pre-publication validation on **`integrate/golden-grounding`**, based on `cb4a3fac31b862b05338c5ebe8687b722d4d8d5f`. Publication is recorded in Git history. The original experimental results, golden sentences, labels and `checks.jsonl` are preserved.

## Live results

The final run took approximately **4 minutes 43 seconds**, from **17:03:46 to 17:08:29 UTC** on October 18. It used the active trained reranker `cross-encoder-16cd8f0835fdc919`, policy `preserve-rules-dollar-basis-v2`, parser `fred-calculation-rules-5`, verifier `fred-calculations-5`, and contract `0.8.0`. Model/index identity was stable before and after. Reranking was applied on 171 requests; the remaining requests legitimately skipped it. Its weights and serving policy were not changed.

| Frozen gold label | Claims | Correct label | Current result for remaining claims |
| --- | ---: | ---: | --- |
| SUPPORTED | 75 | 75 | None |
| REFUTED | 70 | 70 | None |
| NO_CONCLUSION | 18 | 18 | None |
| OUT_OF_SCOPE | 11 | 0 | All 11 request clarification (`ABSTAIN`) |
| **Total** | **174** | **163** | **93.68% exact agreement** |

There were **zero request errors** and **zero wrong decided verdicts**. Of the 18 numerical abstentions, 14 report missing exact observations and four reject relative changes from nonpositive baselines. The 11 interpretation abstentions remain failures in the denominator: an unknown phrase is not proof that the catalog excludes its subject.

For comparison, [Martin's archived pre-integration report](../docs/milestones/ms2/evidence/martin-2026-10-18/golden-raw-text-live.json) scored **1/174 (0.57%)**, with 173 interpretation abstentions and no request errors. That is an archived baseline, not a fresh replay of the old application. The experimental standalone result was also 163/174; this new report establishes the result through the integrated running system.

Evidence:

- [Complete live responses, metrics and runtime readiness](results/integrated-live-2026-10-18.json).
- [Independent score recomputation, unchanged inputs, runtime/source hashes and test summary](results/integration-validation-2026-10-18.json).
- [Recorded real FRED observations used only for offline regression](evidence/grounding-observations-2026-10-18.json).

## Small, staged changes

| Stage | Integration | Main files |
| --- | --- | --- |
| 1. Names | Accept plain U.S. unemployment terminology while retaining explicit reviewed aliases. | `configs/catalog.yaml` |
| 2. Wording | Preserve the old grammar; add a separate compositional fallback for common comparisons, thresholds and changes. Reject unreviewed qualifiers, negation, causal statements and vintage assertions rather than dropping them. | `ml/.../inference/grounding.py`, `composition.py`; `configs/metric_phrases.json` |
| 3. Periods | Resolve exact monthly, quarterly, annual/fiscal and daily/weekly observations. Use a reviewed fiscal calendar instead of inferring it from the earliest catalog observation. Existing reference-clock, relative-date and annual-mean logic remains intact. | `ml/.../inference/check_periods.py`; fiscal settings in `catalog.yaml` |
| 4. Candidates | Keep semantic retrieval/reranking; supplement it with real indexed exact-ID records for independently recognized metrics. Validate all returned metadata and chunk provenance as before. | `services/api/.../retrieval.py` |
| 5. Verification | Retain the old verifier. Route extended checks to a separate exact-rational verifier after validating observations, units, dates, uniqueness and common acquisition/realtime provenance. | `verification/compositional_verifier.py`; small dispatch in `quantitative_verifier.py`; generalized `observations.py` |
| 6. Consumer | Add typed `verification_check` to contract 0.8.0, regenerate schemas/TypeScript, validate it in the client, disclose interpreted readings and distinguish two source series. | `packages/contracts/`, `apps/web/api/`, `LiveClaimReview.tsx` |

New operations include exact thresholds, rounded level claims, directed amount changes, relative percentages, percentage points, monthly year-over-year inflation, and reviewed cross-series comparisons/conversions. Alternative readings must agree. Calculations explain every reading and cite the complete validated evidence set; their scalar result is explicitly the first reading's result.

No LLM or LLM API key is used. Interpretation is deterministic. The existing MiniLM model still ranks metadata candidates; it does not decide truth. The API continues to fetch only required observations, never all series histories. The recorded test data is absent from the runtime image and cannot become an application fallback.

## Tests and checks

| Check | Result |
| --- | --- |
| Before changes: targeted API/grounding/date/evidence/contract tests | 178 passed, one opt-in test skipped |
| Stage 1 alias/retrieval/date checks | 76 passed |
| Stage 2 existing grounding and date checks | 55 passed |
| Combined targeted compatibility checks | 180 passed |
| Final API Docker suite, including generated templates, contracts and all golden regressions | **3,422 passed** |
| Frontend Node checks | **68 passed** |
| Frontend schema drift, formatting, lint, typecheck and production build | **Passed in pinned Linux Docker image** |
| Desktop/mobile workflows and visual baselines | **16 passed** |
| Browser → Nginx → actual API/parser/verifier with isolated synthetic external sources | **One passed** |
| Additional browser checks against running real RAG/FRED: threshold and cross-series claim, including opening the interpretation drawer | **Two passed; no JavaScript errors** |
| All actual live response bodies through the frontend runtime contract validator | **174/174 accepted** |
| Full unchanged golden set through the running stack and real FRED | **163/174; zero errors** |
| Result/source integrity checks | **All 10 passed** |

The API suite includes the new [`test_application.py`](test_application.py). It mocks only RAG/FRED HTTP transport, exercises the production API, adapter, interpreter, observation client and verifier, and uses **269 recorded real observation points**. Raw-text search returns no candidates in this fixture; production rules must independently resolve IDs before the fake index returns matching catalog records. The fixture has no answer labels or claim IDs. The evaluator compares labels only after receiving the application response.

The outside-catalog regression cases intentionally assert clarification; passing those tests does **not** make the corresponding live label predictions correct. Other tests cover previously unseen country qualifiers, unsupported causal/vintage/negated wording, strict thresholds, negative baselines, fiscal dates, signed deficits, cross-series result units, corrupted metadata and provenance.

One old development-only fixture called plain "unemployment rate" unsupported. Its expectation was updated to the newly supported alias. The 174 golden records and their check specifications were not modified. During validation, tests also caught silent extra-period interpretation, fiscal-date inference, and an incorrect cross-series display unit; those were fixed before the final live run.

An earlier Windows-native `npm run check` completed tests and building but exited with a native `UV_HANDLE_CLOSING` assertion. Final frontend validation used the passing pinned Linux Docker build used by CI. No dependency changes were made to work around that host-specific exit.

## Repeat the checks

From the repository root:

```powershell
# Recorded real-data regression; does not need a FRED key.
uv run --project services/api --locked python -m pytest golden_dataset/test_application.py -q

# API CI suite, including the golden application tests.
docker build --target tests -f services/api/Dockerfile -t antagonist-api-tests .
docker run --rm antagonist-api-tests

# Live evaluation: needs the stack, active reranker, and server-side FRED key.
# Choose a new output filename: existing reports are never overwritten.
python -m scripts.evaluate_golden --reference-date 2026-10-18 --output golden_dataset/results/new-live-run.json
```

Deploy/rebuild API and frontend together because the live consumer expects schema 0.8.0. No re-ingestion or retraining was required: the catalog's raw metadata fingerprint, Chroma collection and transformer weights are unchanged.

## Limits and review

This vocabulary and grammar were developed using the existing team golden set. The result is **development regression performance**, not 93.68% accuracy on unseen users or independently sampled claims. General natural-language access to all 1,000 series is not established. Unqualified economic names use the reviewed conventional U.S. definitions; other qualifiers must be explicitly recognized. The extended path remains a bounded interpreter, not a general language model.

Outside-catalog classification is still unfinished. The correct next work is a reviewed coverage/absence policy and fresh human-written evaluation, not mapping every unresolved sentence to `OUT_OF_SCOPE`. The original research remains available in [Harel's experiment directory](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/golden-grounding-2026-10-18/README.md).

Local application: **http://127.0.0.1:5175/**. Review the code, report and remaining coverage gap alongside the integration commit.
