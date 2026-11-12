# Test coverage review — November 4, 2026

**Historical pre-integration review.** Subsequent
[argument integration](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md),
[ERE integration](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md) and
[cloud deployment](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
have their own evidence. The executed counts, failures and then-open gaps below
remain this review's dated observations, not the current feature inventory.

**Scope:** the implemented single-claim application before MS3 work. This review
checks existing behavior and repairs reproduced defects; it does not implement
argument extraction, inference evaluation, forecasting or cloud deployment.
Commands and suite locations are in the [test guide](../../tests/README.md).
The [MS3 plan](../milestones/ms3/PLAN_ms3_v2.md) remains proposed work.

## Executed checks

| Check | Result in this review | What it establishes |
|---|---|---|
| API, contracts, grounding, verifier and recorded golden regression | Baseline 3,431 passed; after the two fixes, 3,441 passed in locked Windows uv and rebuilt Linux Docker with network disabled | Real parser, calculations, contracts, API orchestration and transport validation with controlled external evidence |
| RAG test image | 87 passed, 2 optional checkpoint tests skipped; network disabled | Ingestion, metadata/chunk retrieval, temporary real Chroma with a fake encoder, reranking policy/failure handling and logging |
| Restored real checkpoint CPU parity | 1 passed separately, checking 3 recorded cases; network disabled and restored model mounted read-only | The restored weights match the fixture hash, reproduce frozen scores/order within tolerance and leave input records unchanged; not a new model-quality benchmark |
| ML export tests | 6 passed in the locked ML environment | Immutable checkpoint export and file validation; no training or real inference implied |
| Reranker training environment | 7 passed in a freshly rebuilt locked Docker test image with network disabled | Frozen dataset identities, train/evaluation separation, held-out series exclusion, invalid-input rejection and refusal to overwrite an existing run; no model training or downloads |
| Frontend check/build | 68 unit/render checks passed, with contract drift, formatting, lint, type checks and production build | Frontend state and mapping behavior |
| Browser workflows | 16 passed | Desktop/mobile Chromium workflows with controlled API responses |
| Isolated production-path browser smoke | 1 passed | Browser → Nginx → API → parser/verifier with synthetic external dependencies |
| Dependency/security checks | npm: no high/critical advisories; 3 moderate and 2 low remain. Patched frontend image: 0 high/critical findings in the pinned Trivy scan | Scan results at execution time, not absence of every vulnerability or a scan of all service images |
| Source-data integrity | 9 regression tests and 80 registered data/evidence/pointer files passed on Windows and Linux | Portable content identities and inventory completeness within declared scopes; no cloud credentials or downloads |

The 3,441 count includes ten new regression cases and the unchanged golden tests;
do not add the golden count again. The new, separate source-data integrity tests
are recorded by their own CI job and are not included in this checkpoint's count.
Historical milestone results remain dated evidence and have not been rewritten.

The training check used the exact Dockerfile and `--network none` command in
[the training workflow](../../.github/workflows/reranker-training.yml). Its
Dockerfile-specific allowlist overrides the root `.dockerignore`; the root DVC
cache/backup exclusions therefore do not change its inputs. The workflow's
existing path filters cover the copied experiment files, ML sources, contracts,
configuration and RAG catalog/chunking/cleaning modules. No filter expansion was
needed. These seven checks do not train weights, reproduce model quality or
validate cloud training; those remain separate runs.

The separate checkpoint run selected
`tests/integration/test_reranker_runtime.py::test_exported_checkpoint_matches_frozen_experiment_on_cpu`
in the current RAG test image, with `RERANKER_TEST_MODEL_PATH` pointing to the
read-only `series-reranker-v1` directory restored by the data recovery preflight.
The full frozen external-example benchmark was not enabled. This demonstrates
local artifact recovery and CPU loading/parity; it does not demonstrate GCS access
or current live retrieval quality.

Observed warnings were upstream TestClient/httpx and Chroma asyncio deprecations;
they did not fail these checks. Counts are passing test cases, including parameters,
not a line/branch coverage percentage. No coverage percentage was measured.

## Defects reproduced and corrected

### Unsupported quantities were silently omitted

The compositional parser could turn “10 percentage points higher” into a
direction-only comparison, or “above 5% and below 10%” into only the first
threshold. A positive/negative sign branch could similarly ignore an explicit
threshold. That could decide a weaker claim than the user submitted.

[composition.py](https://github.com/harelgabainew/AC215_3_Continents/blob/c0897de/ml/src/antagonist_ml/inference/composition.py) now inspects
quantities before early-return branches. It rejects multiple thresholds and
quantified forms that its selected operation cannot represent. Supported change
and threshold calculations remain available. The parser identity is now
`fred-calculation-rules-6`; recorded rules-5 results retain their original identity.

The new [regression cases](../../tests/unit/test_compositional_grounding.py)
exercise the production pipeline with valid candidate metadata. They require an
unresolved interpretation, original text preservation and no observation request.
The original 174 golden sentences and expected labels were not changed.

### Current-only FRED series could reject a realtime pin

The [observation client](../../services/api/src/antagonist_api/observations.py)
fetches exact dated points. Its first response supplies `realtime_start` and
`realtime_end`; subsequent requests are pinned to that interval. This is
consistency across one analysis, not support for historical first-release claims.
The API's language-resolution reference date does not select an ALFRED vintage.

Live checks reproduced FRED's specific 400 rejection for SP500 and DJIA when an
older realtime interval was requested: these series are unavailable in ALFRED.
Current-day SP500 pinning succeeded in the same review. FRED documents the
[realtime request parameters](https://fred.stlouisfed.org/docs/api/fred/series_observations.html)
and [ALFRED's revision-history role](https://fred.stlouisfed.org/docs/api/fred/alfred.html).

Only that explicit capability error now permits one retry without realtime
parameters. **The returned payload and every observation must still match the
original response's interval exactly.** A later vintage is rejected; unrelated
400/500 responses are not retried this way. Exact observation dates, raw units,
row counts and all other provenance checks remain enforced. The client never
relaxes an explicitly requested historical snapshot into current revised data.

[Regression tests](../../tests/unit/test_observations.py) cover both affected
series, unchanged requested dates, matching provenance, interval drift and
unrelated/malformed provider errors. The historical October 20 failure record
remains evidence of the prior behavior. These targeted live probes are not a new
full live golden score.

## Coverage strengths and remaining limits

| Boundary | Existing evidence | Limit or next useful check |
|---|---|---|
| Meaning before numerical verification | Full-match grammar, qualifier rejection, temporal rules and new quantitative-abstention cases | Add independently written adversarial statements, especially compound predicates and quantity/unit paraphrases, before broadening accepted language |
| Catalog-wide deterministic templates | 3,000 synthetic cases over 1,000 series | This verifies reviewed templates and arithmetic; it does not establish arbitrary-language coverage or numerical history availability for all series |
| Golden application behavior | 174 unchanged sentences through real production components with recorded observations; 11 unresolved outside-catalog cases explicitly abstain | Reused development material is not an independent generalization benchmark; mocked transports do not establish current FRED availability |
| Evidence integrity | Units/geography/date/source checks, exact decimals, missing/duplicate rows, positive-baseline policy and same-vintage acquisition | Live provider changes and revision windows need explicitly recorded live runs |
| RAG/model integration | Chunk/config fingerprints, stale-chunk replacement, candidate preservation, bounded concurrency and failure fallback; separate restored real-checkpoint CPU parity passed | The ordinary RAG run skips real weights; the full frozen external-example evaluation and current full live-model HTTP evaluation were not rerun |
| Transport and UX | API validation/failure tests, frontend state tests, browser workflows and isolated proxy/API smoke | The isolated smoke uses synthetic sources; it is not full production RAG/FRED or a cloud deployment test |
| Reproducible data | New manifest/pointer-byte validation and independent `data-integrity` CI job | Source hashes and pointer bytes do not validate DVC YAML semantics, remote object existence, download permissions or a successful clean-machine restore |
| Security | npm audit and frontend runtime-image scan now execute independently | Moderate/low advisories remain; backend/RAG image scanning is not covered by this frontend gate |
| MS3 models and operations | Detailed proposed acceptance checks in the plan | Argument extraction, premise/inference separation, ERE scientific evaluation and cloud operation are not implemented or tested yet |

The highest-priority additions are independent semantic challenge cases, a
recorded release run with the actual model and live dependencies, and a clean
data restore that proves remote recoverability. Use the existing opt-in tests
where they already cover those boundaries; add new tests only for uncovered
behavior. Add MS3 feature tests with their implementations rather than counting
blank scaffolds or proposed acceptance criteria as coverage.

The files `tests/integration/test_retrieval_pipeline.py`,
`tests/smoke/test_services_start.py`, `tests/unit/test_claim_contracts.py` and
`tests/unit/test_fred_normalization.py` remain comment-only scaffolds and collect
no tests. Existing active suites cover several of their intended boundaries;
their presence does not add coverage.
