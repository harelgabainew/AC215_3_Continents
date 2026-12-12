# ERE integration plan — Martin's predictor-selection prototype

**November 12 reconciliation:** the [November 11 cloud record](evidence/cloud-deploy-2026-11-11/README.md)
adds a successful [Vertex snapshot/selection/validation pipeline](../../../services/ere/vertexpipeline/README.md),
GCS bundle publication and deployed Cloud Run ERE bundle loading. Cloud
deployment is no longer wholly proposed. Stage 4 forecasting/evaluation remains
unimplemented; stage 5 has partial evidence, not full acceptance: independent
recovery, an end-to-end cloud ERE request and complete rollout/rollback evidence
remain open. W&B/Vertex MiniLM training is a separate unmet requirement.
The earlier proposal and November 6 inspection below retain their original scope.

**Stages 1–3 implemented locally · November 6, 2026.** Harel authorized continued
integration. The [stage 1 record](evidence/ere-stage1-2026-11-06/README.md) covers
frozen histories and notebook parity, [stage 2](evidence/ere-stage2-2026-11-06/README.md)
covers the internal report service, and [stage 3](evidence/ere-stage3-2026-11-06/README.md)
covers passed-gate attachment and Statistical context UI under contract 0.10.0.
A monthly CPI-growth claim maps only when its typed factual check is an explicit
percentage change between adjacent months; UNRATE must be a level comparison.
Ordinary YoY inflation is unsupported by this pilot. Shared request budgets and
failures preserve independent facts. Cloud release, wider profiles, held-out
forecasting and uncertainty remain open; no teammate sign-off is inferred.

The original proposal below remains the planning baseline. Implemented locations
include `configs/ere_pilot.yaml`, `ml/src/antagonist_ml/ere/{history,features,selection,runner,artifacts}.py`,
`services/ere`, the shared `ere_mapping.py`, API adapter/client and frontend evidence
panel. Proposed evaluation/training/cloud entrypoints below do not exist merely
because they appear in the plan.

For implementation review, use [ERE_MARTIN_REVIEW.md](ERE_MARTIN_REVIEW.md).
It maps the original prototype to the actual files and exact validation evidence;
the remaining sections below retain the proposal and original acceptance gates.

Originally, Harel requested fetching Martin's code and planning
its integration. Local `main` was fast-forwarded to
`6ae860e126fc0d278be5be0d76c2adbb6c171512`. This document records the inspection and
recommended implementation sequence against that handoff. Decisions proposed here
are not recorded team agreement.

This supplements [PLAN_ms3_v2.md](PLAN_ms3_v2.md) and uses the implemented
[argument flow](../../architecture/argument-verification-flow.md), rather than that
older draft's superseded grounder, discussion routing or 0.8 contract assumptions.
The contract at inspection was 0.9.0; the integrated application is now 0.10.0. Keep Martin's notebook and audit as authored.

## 1. What arrived and what it establishes

- [Notebook](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/martin/predictor_selection_design.ipynb): eight
  code cells with saved outputs, using Python 3.14.7 according to notebook metadata.
- [FRED helper](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/martin/helpers.py): direct current-vintage
  series fetching; credentials supplied through environment or a hidden prompt.
- [Martin's observations](audit/audit-martin.md): an in-progress audit, including
  concerns about causal interpretation and scaling. This is additional authored
  feedback, not a requirement to reopen Harel's finished audit or wait for another.

The notebook models UNRATE using its own lags, CPIAUCSL and five controls: INDPRO,
FEDFUNDS, RSAFS, BUSLOANS and MCOILWTICO. Its window is January 2000–September 2025.
ADF selects levels or monthly percentage changes; BIC selects 1–6 lags on a common
sample; backward selection removes entire predictor lag blocks while retaining
the target's own lags. This is a single-equation dynamic regression, not a full VAR.

The **saved outputs**, not newly reproduced FRED results, select three lags and
remove CPI first (BIC 505.477146 → 489.258312), then oil price and retail sales.
Industrial production, policy rate and business loans remain. This means CPI's
monthly-growth block was not retained under that procedure and sample. It does
not mean inflation cannot affect unemployment, nor assess whether either rose.

Missing from this handoff: dependency lock, immutable full numerical snapshot,
reusable package/tests, exported model/report bundle, held-out evaluation,
forecast intervals, serving API and cloud execution evidence. Notebook outputs
alone cannot reproduce its precise estimates after FRED revisions.

**Independent inspection checks:** all code cells parsed. In an isolated Python
3.13.5 environment with pandas 3.1.1 and statsmodels 0.15.0, the notebook's selection
code ran on seeded synthetic monthly data: the strong predictor was retained,
target lags remained, candidate samples matched, and accepted removals reduced BIC.
The ADF result-object API worked. A separate missing-month probe demonstrated
positional lag compression after `dropna()`. These are small offline checks,
not a full robustness suite or reproduction of Martin's FRED results. No provider
keys, live training or application changes were needed. The local diagnostic
script is ignored at `artifacts/ere-review-2026-11-06/probe.py`; reproducible
maintained tests and a project dependency lock are stage 1 deliverables.

## 2. Integration meaning and boundaries

**Recommendation:** preserve Martin's method as a named predictor-selection
diagnostic, then evaluate a forecasting extension separately. Never convert
retained/removed into a SUPPORTED/REFUTED verdict on the relationship.

| Layer | Question | Displayed result |
|---|---|---|
| Existing verifier | Did each historical quantity behave as stated? | Existing independent factual verdict and evidence |
| Existing factual gate | Are all required facts supported? | Passed, failed, unresolved or unsupported |
| First ERE slice | Did this predictor survive BIC selection in the declared sample and model? | Retained/not retained; explicitly in-sample diagnostic |
| Evaluated extension | Did adding this predictor improve forecasts on unseen dates? | Paired full/reduced losses and evaluation provenance |
| Forecast extension | What does the model predict for an eligible future period? | Estimate and evaluated uncertainty, separately requested |
| Causal interpretation | Did this factor cause the historical change? | Not established by these methods |

Harel's gate remains: a refuted required claim stops assessment of that link;
other claims retain their results. ERE runs only after a passed gate and its own
eligibility checks. A single factual claim without a link makes no ERE call.
First release supports one premise → one conclusion per eligible link. Multiple
independent links can be checked with bounded work. A joint multi-premise claim
must not be silently split into pairwise tests: return an explicit unsupported
result until joint predictor-group evaluation is implemented.

BIC selection is not a replacement for the broader plan's forecasting,
uncertainty and held-out predictive-information goals. Changing those goals needs
an explicit decision. The course requires tracked reproducible cloud training,
an automated ML workflow, deployment, monitoring and a tested prediction API;
it does not prescribe this particular ERE method. A notebook or report-only
endpoint does not establish those deliverables. [Official MS3 requirements](https://harvard-iacs.github.io/2026-AC215/milestone3/).

## 3. Issues to resolve before connecting the model

| Finding | Required handling |
|---|---|
| The app's inflation rules use year-over-year CPI; the notebook uses monthly CPI growth | Match the full metric definition, not just series ID. Preserve the original monthly diagnostic; evaluate a separate YoY profile before using it for ordinary inflation claims. Never silently relabel the notebook result. |
| Grounding can preserve multiple valid series readings | Read `verification_check` and its alternatives, not just `selected_series`. Initially require one unambiguous profile or return `ambiguous_metric`; later evaluate all readings explicitly. |
| The notebook's window is fixed, while users specify their own periods | Carry claim periods and report window separately. A broad report is contextual evidence, never a test of causation within the user's particular interval. Outside supported temporal scope, decline attachment. No ad hoc fitting on a short two-date window. |
| ADF can change the target/predictor meaning based on the sample | Freeze semantic metric first; record statistical transforms separately. Unemployment relative growth is not a percentage-point change. Fit selection only on permitted training data for any held-out evaluation. |
| `dropna()` precedes positional shifts | Validate the monthly calendar and reject interior gaps before lagging. Otherwise one row back can mean two months ago. Only documented leading transform/lag warmup rows may be removed automatically. |
| Percentage changes are not safe for every series | Check finite values, zero denominators and approved sign/transform rules. Do not apply the positive-value pilot policy to all 1,000 series. Reject constant/short/singular designs and failed diagnostics explicitly. |
| Stock/flow comments propose summing flows | Remain monthly initially. A rate, percentage growth or index is not a currency flow to sum. INDPRO is an index; quarterly aggregation requires its own reviewed metric-specific rule. |
| No untouched evaluation set or intervals | Keep the existing result labelled in-sample; add chronological evaluation and calibration before predictive-performance or uncertainty claims. |
| No pinned dependencies; notebook Python differs from production | Reproduce in an isolated environment, then lock a compatible Python 3.13 runtime. `adfuller(..., result_object=True).pvalue` needs the appropriate statsmodels API, not an assumed old version. |
| FRED helper returns provenance but notebook discards it after loading values | Persist raw observations, vintage/acquisition metadata and hashes. Bound acquisition and sanitize errors; URLs contain credentials. Never expose an upstream exception URL. |

Sources: [current metric rules](../../../configs/metric_phrases.json),
[shared contracts](../../../packages/contracts/src/antagonist_contracts/models.py),
[statsmodels ADF API](https://www.statsmodels.org/stable/generated/statsmodels.tsa.stattools.adfuller.html),
[FRED INDPRO metadata](https://fred.stlouisfed.org/series/INDPRO).
The notebook already uses the same rows for candidate BIC comparisons and keeps
target lags; preserve both properties. ADF non-rejection is not proof of
nonstationarity, and backward selection is not a guarantee of the global optimum.

## 4. Exact implementation locations

Paths below are **proposed** unless explicitly described as existing. Production
must not import `experiments/` or execute the notebook.

| Location | Work |
|---|---|
| `configs/ere.yaml` | Versioned profiles: target/predictor direction, semantic metrics, controls, transforms, monthly calendar, cutoffs, sample/resource limits and released coverage |
| `ml/src/antagonist_ml/ere/history.py` | Bounded full-history acquisition and immutable snapshots; keep the existing exact-observation client focused on factual checks |
| `ml/src/antagonist_ml/ere/eligibility.py` | Catalog identity, definitions, frequency, continuity, missingness and artifact/report coverage; typed rejection reasons |
| `ml/src/antagonist_ml/ere/features.py` | Shared training/serving transforms, named lag blocks, common calendar and feature ordering |
| `ml/src/antagonist_ml/ere/selection.py` | Extract Martin's ADF/BIC/block-selection algorithm with explicit config, deterministic ties and diagnostics |
| `ml/src/antagonist_ml/ere/evaluation.py` | Chronological folds, baselines, full/reduced comparisons, calibration and per-origin predictions |
| `ml/src/antagonist_ml/ere/artifacts.py`, `inference.py` | Validate versioned model/report bundles; load approved artifacts and predict without request-time training |
| `ml/src/antagonist_ml/training/train_ere.py`, `export_ere.py`; `scripts/prepare_ere_data.py` | Reproducible prepare → fit/evaluate → export entrypoints and tracking |
| `ml/pyproject.toml`, `ml/uv.lock` | Optional ERE scientific dependency group/extra, preserving the lightweight API extraction environment |
| `services/ere/` | Own locked project, Dockerfile and model/report API; no scientific dependencies required in the web or main API image |
| `packages/contracts/src/antagonist_contracts/ere.py`, existing `argument.py`, `models.py`, `__init__.py` | ERE request/result types and coordinated response version bump, proposed 0.10.0 |
| `services/api/src/antagonist_api/ere_client.py` | Bounded service calls, correlation IDs, cancellation, validated response and typed operational failures |
| `services/api/src/antagonist_api/orchestration/ere_adapter.py` | Map validated claim meanings and a passed link to an exact ERE profile; never ask RAG relevance scores to choose causal controls |
| Existing `orchestration/argument_pipeline.py`, `argument_gate.py` | Compute gates first, attach ERE outcomes afterward, preserve factual results and remove unconditional ERE-unimplemented copy only when accurate |
| Existing `services/api/src/antagonist_api/main.py`, `dependencies.py` | Inject the client/config where the real route is implemented; `routes/analyze.py` is still a comment-only placeholder |
| Existing `apps/web/api/contracts.ts`, schema generator, generated types | Validate new states, references and invariants; do not edit generated types by hand |
| Existing `apps/web/features/workspace/ArgumentWorkspace.tsx`; new `ERERelationshipEvidence.tsx` | Relationship result card and expandable method/data/evaluation evidence; preserve individual evidence screens |
| `compose.yaml`, `.env.example`, `tests/frontend_integration/compose.yaml`, `.github/workflows/test.yml` | Optional ERE runtime, deterministic service fixture, separate offline scientific tests and image build |

Add report/data manifests and an ERE-specific DVC pointer following
[data versioning](../../../data/README.md). Do not overwrite the Chroma index
pointer. Preserve Martin's historical notebook output; new snapshots receive new
identities. A bundle must include profile, feature order, coefficients/model,
transform state, selection history, diagnostics, sample dates/count, snapshot and
report hashes, dependencies, code revision and training/tracking run identity.

## 5. Contracts and request flow

Proposed model-service operations: `POST /api/v1/relationships/analyze` returns a
released diagnostic or evaluated report; `POST /api/v1/forecast` serves approved
forecasts; `GET /api/v1/capabilities` lists released profiles; health/readiness
checks establish process/artifact health without fitting or calling paid providers.
The browser continues to call the main `/api/v1/analyze` route.

ERE requests bind `analysis_id`, `link_id`, premise/conclusion IDs, operation,
profile/version, target and predictor metric identities, claim periods, report
scope, and cutoff policy. Configuration supplies reviewed controls. Validate these
against artifact coverage; a client cannot choose arbitrary code, paths or models.

Keep the factual `gate` unchanged. Proposed `ere_status` values are `completed`,
`blocked`, `unsupported`, `unavailable` and `error`, with typed reasons such as
`ambiguous_metric`, `metric_mismatch`, `insufficient_history`, `missing_month`,
`relationship_not_evaluated`, `cutoff_not_supported`, `artifact_invalid` or
`timeout`. The nested result distinguishes:

- `predictor_selection`: retained/removed blocks, target, controls, chosen lags,
  BIC/selection history, sample window, transforms, `evaluation_mode: in_sample`.
- `predictive_information`: held-out paired full/reduced losses, units, dates,
  counts, exclusions and report identity, only when actually evaluated.
- `forecast`: target/origin, estimate, interval status and evaluated uncertainty,
  only for a supported explicit forecast request.
- Shared provenance and limits: method/artifact/snapshot/report IDs,
  `causal_status: not_established`, and direction/magnitude not assessed by selection.

Distinguish completion of a statistical diagnostic from evaluation of the asserted
inference: keep `RelationshipAssessment.assessment_status` as `not_assessed` for
this slice. `Argument.links` remain extraction records, never truth assessments.
At the planning baseline the backend and frontend required passed gate → ERE
unavailable. Stage 3 replaced those invariants together. Completed ERE requires a passed gate, a valid matching
payload and provenance; blocked results cannot carry model conclusions. Validate
finite estimates/BIC, referenced IDs, sample bounds and units.

Pipeline: extract → verify every eligible claim → factual gates → eligible profile
lookup → bounded ERE service call → attach result → render. Start with a proposed
10-second **total ERE-stage budget**, sequential/deduplicated requests across at
most 12 extracted links, within the existing overall deadline. Tune from measured
latency; do not add 10 seconds per link beyond the request budget. No training or
unbounded full-history downloads during analysis. ERE failure returns successful
factual results with an explicit relationship error, rather than failing the
entire argument. Disabling ERE retains factual analysis and reports unavailable.

Explicit forecast statements need a separate adapter in a later stage: the current
pipeline skips them and the factual gate requires historical statements. Do not
pretend a forecast has passed historical verification or relax that invariant to
make a demo work. Define a typed forecast execution result, independent eligibility
and UI before enabling this path. Link diagnostics can ship before that extension,
but must not be called the complete MS3 product delivery.

## 6. UI and example behavior

Keep **Single claim** as one person's argument. Keep C1/C2/C3 factual cards and
their existing evidence buttons. Under each relationship, show factual prerequisites
first, then a separate **Statistical context** card. Expand it to show predictor,
target, controls, metric definitions, data window, lag order, method, selection
history, report version and limitations. No combined truth percentage or causal
green/red verdict. Discussion remains a separate demo.

Example path, conditional on verified data:

1. User submits two historical claims with an asserted connection.
2. Jev extracts C1, C2 and L1; the existing verifier checks both independently.
3. If either is refuted, L1 remains blocked; no ERE call is made. The current
   default frontend example deliberately exercises this case and cannot prove ERE
   integration works.
4. If both are supported, the adapter checks their exact definitions and direction.
   A YoY inflation claim cannot consume the existing monthly-inflation notebook
   report; initially show an honest profile mismatch unless a YoY report exists.
5. For a matching released profile, show its actual result, for example:
   “This predictor was not retained by BIC selection in the displayed historical
   model. This is an in-sample result; causation and the claimed direction remain
   unassessed.” Do not hard-code Martin's result for other inputs.

Select a real, unambiguous, all-facts-supported example after profile selection
and verify it with FRED. Keep both blocked and completed examples in acceptance.
Future evaluated forecasts get their own panel; statistical report figures must
never replace observed factual evidence.

## 7. Implementation sequence and acceptance

| Stage | Deliverable and acceptance | Proposed coordination |
|---|---|---|
| 1. Reproduce and freeze | Locked Python 3.13 environment, frozen raw snapshot, tested selection functions and signed-off metric/window/control policy; recorded notebook results remain historical until independently reproduced | Harel/Martin resolve method; no assumed sign-off |
| 2. Diagnostic service | Load an immutable selection bundle; typed capabilities/unsupported responses; local Docker smoke; no fitting on requests | Harel/Martin supply package and API; Pam reviews resource/auth interface early |
| 3. Application wiring | Gate/profile adapter, coordinated contracts and UI; controlled offline service tests; ERE failure preserves facts | Harel/Martin |
| 4. Evaluation/forecasting | Chronological held-out comparison, calibrated/evaluated uncertainty, exported predictions and a supported forecast API; explicit forecast adapter/UI | Harel/Martin; Pam runs the tracked cloud workflow |
| 5. Release and reproduce | Cloud run/revision/log identities, full-stack live example, second-person reproduction, updated docs and separately published shared frontend | Pam cloud; Harel/Martin application and evidence |

For stage 4, use target-only persistence/autoregression baselines in exact target
units. Compare otherwise matched full and reduced models with the claimed
predictor's entire lag group present/absent. Freeze control-selection policy on
training/development data; do not select controls or lags from the holdout. Keep
the predictor mandatory in the full comparison rather than allowing selection to
remove it and then claiming its contribution was tested. Use paired evaluation
origins and distinguish this experiment from the original backward-selection
diagnostic. Choose split dates, calibration policy and quality thresholds before
final scoring; preserve negative results. Revised snapshots do not recreate
historical information availability. Include release-lag rules or label evaluation
retrospective with the precise limitation.

Keep catalog-wide eligibility routing with explicit unsupported outcomes, but
publish actual validated profile counts. Martin's one pair is a pilot, not a
validated thousand-series model. The broader plan's cohort proposal remains open;
reducing it or dropping forecasting is a scope decision, not an implicit result
of integrating this notebook. Use dependency gates above rather than treating
the old November 5 checkpoints as completed or inventing teammate dates.

## 8. Required tests and release checks

- `tests/ml/test_ere_features.py`, `test_ere_selection.py`: monthly gaps, missing
  markers, non-finite/constant/short data, zero/negative bases, target transforms,
  common BIC sample, lag direction, full-block removal, target-lag preservation,
  deterministic ties, singular designs and artifact load/predict parity.
- `tests/ml/test_ere_evaluation.py`: no future rows in transforms/selection,
  label availability, paired cohorts, predictor group fully removed from reduced
  training, baseline target units, calibration separation and report hashes.
- `tests/contracts/`: every status/payload invariant, dangling/wrong-direction
  IDs, metric mismatches, invalid numeric/provenance fields and schema drift.
- `tests/unit/test_ere_adapter.py`, `test_ere_client.py` and existing gate tests:
  single claim/no link, passed/failed/unresolved/unsupported gates, multiple links,
  multi-premise refusal, alternative readings, timeout/cancellation and disabled ERE.
- `tests/integration/test_argument_pipeline.py`: injected ERE success and failure;
  success requires passed facts, and service failure must preserve all claim results.
- Frontend Node tests, desktop/mobile browser tests and isolated Compose integration:
  completed/blocked/unsupported/offline cards, evidence selection, no causal claim,
  stale results hidden after edits, existing demo and single-claim behavior retained.
- Separate scientific CI environment/image; offline jobs use synthetic history and
  service fixtures, no FRED credentials. Real provider/model/cloud checks are opt-in
  and recorded separately. Build API, ERE and frontend images and check startup,
  artifact readiness, authentication, request budgets and rollback.

Update current architecture, flow, contracts, test/data guides, team handoffs and
tracker with actual implementation/evidence at each stage. Record supported profiles
in capabilities, not duplicated hard-coded lists across docs. Publish GitHub and
the [Sites frontend](../../../infra/runbooks/share-preview.md) separately; ERE
requires no new public browser route if it remains behind `/api/v1/analyze`.
That original handoff proposed reviewing `origin/feature/api-pulumi-deploy` for
reuse. The stacks are now merged and cloud execution has the later evidence
above; branch existence alone was never execution evidence.

## 9. Decisions to confirm before implementation

1. Accept selection as a labelled diagnostic while retaining the broader evaluated
   forecasting goals, or explicitly revise that product scope.
2. First released metric profiles: reproduce monthly CPI → UNRATE, then add the
   app-compatible YoY profile; do not silently substitute one for the other.
3. Report temporal policy and controls: contextual fixed-window reports initially,
   exact supported directions, treatment of multiple valid readings and sample limits.
4. Evaluation folds, interval policy, numeric release gates and cohort coverage.
5. Harel/Martin's task leads and Pam's artifact/auth/cloud handoff.

The stage 1 offline foundation now has its own implementation record above.
The internal diagnostic service and exact-profile application/UI attachment are
also implemented. Next: independent review of the pilot, wider semantic profiles,
chronological evaluation, independent artifact recovery and cloud ERE request
acceptance. Evaluated forecasting
remains a later stage.
