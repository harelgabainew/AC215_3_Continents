# ERE research and implementation plan from Dynamic Modeling

**Proposal dated November 27, 2026.** This develops the existing [MS4 W5 proposal](PLAN_MS4.md#ere) into two bounded experiments and a path to application integration. Numerical choices below are recommended defaults to freeze before execution. They are not recorded team decisions or measured improvements. The historical [MS3 method record](../ms3/ere-method-decision.md) remains unchanged.

The objective is to give ERE defensible evidence about predictive relationships: whether a variable adds information beyond a baseline, whether that information persists across periods, and, for suitable series, whether a long-run adjustment term helps. Historical factual verification remains separate.

The first deliverable is a reproducible research report. The application extension serves an evaluated report after its scientific and software checks pass. A negative or inconclusive study is a useful result; it cannot satisfy a claim that forecasting improved.

## Current baseline and scope

Source baseline: `1aeaaf6d5c2efc37efa9e65972a4076b472ce797`.

| Existing component | What exists | Consequence |
|---|---|---|
| Frozen v1 | Immutable monthly CPI-growth to UNRATE-level selection report | Preserve its profile, artifacts and reproducibility |
| Opt-in v2 | FRED acquisition and fresh fitting for eligible pairs with monthly, quarterly or annual model calendars | Broader computational coverage still uses the same in-sample method |
| Statistical engine | ADF levels-or-percentage-change policy, lag-order BIC, backward predictor-block BIC, retained target lags | Own-history modeling already exists; evaluated predictive evidence is the missing addition |
| Research artifacts | Seven raw histories, manifest, profile, report and earlier parity record exist locally | Start with reproducible data already available |
| Application | Optional statistical context after factual gates; bounded requests and strict schemas | Add a distinct report type without changing factual results |

The saved pilot uses January 2000 through September 2025 observations at the November 5, 2026 data vintage. Its fitted sample has 302 observations, three selected lags, and CPI is removed. That is a recorded selection outcome, not evidence that inflation has no relationship with unemployment. See the [service guide](../../../services/ere/README.md), [selection code](../../../ml/src/antagonist_ml/ere/selection.py), and [saved report](../../../artifacts/ere/martin-pilot-2026-11-06/selection/report.json).

The older W5 text describing a service that never computes features applies to frozen v1. On-demand v2 now aggregates and fits data. This proposal uses the current code as its implementation baseline.

The scope is two directed monthly profiles. General catalog-wide validation, causal identification, automatic forecasting in the request path, broad VAR/DFM model searches and GARCH are deferred. GARCH answers a volatility question that these first experiments do not ask.

## What to adapt from the coursework

| Coursework | Method to adapt | Role in ERE |
|---|---|---|
| Assignment 4 | Stationarity checks, meaningful transformations, residual dependence | Check model assumptions and preserve economic units |
| Assignment 7 | Re-estimation at successive forecast origins | Refit using only the training information at each origin |
| Assignment 8 | Matched AR/ARDL comparisons, lag-only forecasts, stability and pandemic sensitivity | Measure incremental predictor information and period dependence |
| Assignment 9 | Outcome-availability checks | Distinguish chronological rows from information actually available |
| Assignment 10 | Fixed-spread cointegration, error correction, HAC and dynamic diagnostics | Add a separate long-run relationship experiment |

Assignment 8 illustrates the reason for period reporting: adding unemployment claims reduced payroll RMSE from 3.407 to 1.822 across its full test period, but increased RMSE from 0.199 to 0.305 outside 2020-2021. These are saved coursework results, not ERE measurements.

Adapt maintained numerical routines and tests into this repository. Production code must not import the coursework directory or `experiments/`. In particular, Assignment 10's custom test helpers contain sample-size-specific critical-value assumptions; do not copy those tables into a general ERE evaluator.

## Experiment A on CPI and unemployment

### Question and fixed meanings

Test whether past monthly CPI growth improves one-observation-step-ahead prediction of the unemployment-rate level beyond unemployment history and the specified controls.

- Target: `UNRATE[t+1]`, in percent. Prediction errors, MAE and RMSE are in percentage points.
- CPI predictor: `100 * (CPIAUCSL[t] / CPIAUCSL[t-1] - 1)`. This profile does not evaluate year-over-year inflation.
- Candidate controls: INDPRO, FEDFUNDS, RSAFS, BUSLOANS and MCOILWTICO. Their role is predictive conditioning; calling them controls does not establish causal identification.
- Primary frequency and horizon: monthly, one observation step.
- Primary estimation window: expanding.

For a fixed-semantic research profile, freeze the saved pilot's observed transformations: UNRATE, FEDFUNDS and oil price in levels; CPI, industrial production, retail sales and business loans in monthly percentage changes. This choice is informed by previously inspected data and must be recorded as such. ADF/DF-GLS results become diagnostics rather than permission to silently change the outcome or CPI definition.

If development diagnostics motivate differencing a rate, specify percentage-point differences in a separate candidate and explicitly reconstruct UNRATE-level predictions. Freeze any selected alternative before the audit. Avoid an unrestricted transformation search.

### Data and partitions

Use the existing hash-verified seven-series snapshot first. Preserve its original vintage and recorded gaps policy. No fresh FRED acquisition is required for this initial experiment.

| Target observation dates | Role | Scheduled forecasts |
|---|---|---:|
| January 2000 to December 2014 | Initial estimation history | None |
| January 2015 to December 2019 | Chronological development | 60 |
| January 2020 to September 2025 | Frozen-protocol retrospective audit | 69 |

Advance one month at a time. Before forecasting a target date, fit only on earlier responses; record the prediction before advancing to the next origin. Earlier audit outcomes may enter later training sets after their simulated availability, as specified by the expanding-window algorithm. They may not be used to revise the frozen algorithm.

The existing snapshot has already influenced development. These partitions provide retrospective evidence; they are not an untouched acceptance set. Record prior exposure and retain subsequent genuinely unused observations for a separately frozen prospective evaluation.

Keep all audit months. Report 2020-2021 and 2022-September 2025 separately, with their counts. Also show development-period results distinctly. No deletion of COVID observations from the headline comparison.

### Comparison models

| Model | Inputs and purpose |
|---|---|
| A0 persistence | Predict the latest observed UNRATE value; establishes a simple operational baseline |
| A1 own-history AR | UNRATE lags, with lag count chosen within training data; measures the value of unemployment persistence |
| A2 matched reduced | UNRATE lags plus training-selected control blocks; excludes CPI |
| A3 matched full | Exactly A2's design plus all CPI lags for the same lag count |

For A2, choose a common lag count from 1 through 6 by BIC, then select nuisance-control blocks by backward BIC. Keep target lags. Use the same maximum-lag-trimmed training rows throughout selection. Retain existing rank and residual-degrees-of-freedom checks, evaluated against the larger A3 design too.

For A3, hold A2's selected lag count, controls, transformation definitions and response dates fixed, add the CPI block, and refit. Do not let the backward selector remove CPI in this paired comparison. This is a prespecified, matched test of adding CPI to the reduced design; independent retuning would answer a different question about two whole modeling procedures.

Reuse the existing lag convention: a training response at month s uses values at s-1 through s-p. A forecast of t+1 uses values at t through t-p+1. No contemporaneous target-month predictor is available to that forecast.

Reproduce the old selector separately as the baseline integrity check. A later algorithm benchmark may run its complete ADF/BIC selection inside every training window, but must invert any changed target transformation into UNRATE-level units. Its predictor-retention frequency remains a diagnostic. This optional benchmark must not delay the first fixed-semantic paired experiment.

## Experiment B on mortgage and Treasury rates

### Question and data profile

Test whether the prespecified mortgage-Treasury spread adds predictive information beyond short-run changes in both rates.

- Input series: MORTGAGE30US and DGS10.
- Aggregate each raw series separately to arithmetic monthly means, following Assignment 10. Retain only completed common months and preserve source observation counts.
- Target: next month's mortgage-rate level. Display errors in percentage points, with an optional basis-point conversion.
- Prespecified spread: `ec[t] = mortgage[t] - treasury[t]`, allowing a nonzero mean.
- Use the two-series system without importing the CPI pilot's five controls. Those controls have different purposes and would shorten the available history.

The present v2 resolver rejects this weekly/daily pair because its coarsest native frequency is weekly. Its stock aggregation would also use last observations rather than monthly means. Add an explicit research profile and aggregation policy, preserving current v2 behavior. See [frequency resolution and aggregation](../../../ml/src/antagonist_ml/ere/live.py).

Start from the frozen Assignment 10 raw downloads, preserving their hashes and November 27, 2026 acquisition date. Bring the necessary raw inputs and provenance into a dedicated research snapshot; do not make the project depend on an external coursework path. Reproduce the 667-month April 1971-October 2026 dataset before evaluating a new model.

### Model and comparisons

For the primary forecast equation, estimate next month's mortgage change from an intercept, the current spread, and lagged monthly changes in both rates. Add the predicted change to the latest observed mortgage level.

`predicted mortgage[t+1] = mortgage[t] + c + alpha * ec[t] + lagged mortgage-change terms + lagged Treasury-change terms`

Use three lags of differences for the first candidate, matching the assignment. The first forecast regressors are changes dated t, t-1 and t-2. The corresponding training equation for a response at s uses the spread at s-1 and differences at s-1, s-2 and s-3.

| Model | Purpose |
|---|---|
| B0 persistence | Simple mortgage-level baseline |
| B1 mortgage-only differences AR | Baseline using mortgage history |
| B2 short-run two-rate model | Mortgage and Treasury differences, without the spread |
| B3 error-correction model | Exactly B2 plus the lagged spread |

The primary scientific comparison is B3 versus B2: it isolates the additional information in the spread. Both models already use Treasury changes. B3 versus B1 addresses the broader contribution of Treasury information and is secondary.

Estimate the second Treasury equation for the adjustment interpretation and system diagnostics, as in the assignment. Mortgage forecasting remains the primary target; a weak Treasury equation cannot be hidden if the full system is described as validated.

### Eligibility and partitions

Assess the rate levels, first differences and fixed spread using training data, with explicit intercept/trend and lag specifications. For the research profile, use intercept ADF with AIC selection over zero through six difference lags; use six fixed DF-GLS lags, with a trend for rate levels and an intercept for the spread and first differences. Record the exact library/statistic/critical-value convention. The separate coursework reproduction retains its original ADF convention; the research profile uses library critical values appropriate to its samples instead of the assignment's hard-coded large-sample tables.

Failure to reject a level unit root does not prove one. Conflicting tests make the long-run interpretation inconclusive. Numerical forecasting and evidence of cointegration are separate report fields: an error-correction candidate may be evaluated under its declared assumptions even when tests do not establish a long-run relation. Do not delete those origins to obtain a better forecast score.

For a future extension that estimates the long-run slope, use an appropriate Engle-Granger or Johansen procedure. The fixed-spread ADF convention is not interchangeable with residual-based cointegration inference. [Statsmodels cointegration documentation](https://www.statsmodels.org/stable/generated/statsmodels.tsa.stattools.coint.html) describes the two-step test and its I(1) assumption; the [VECM documentation](https://www.statsmodels.org/stable/generated/statsmodels.tsa.vector_ar.vecm.VECM.html) specifies adjustment and short-run dynamics.

| Target observation dates | Role | Scheduled forecasts |
|---|---|---:|
| April 1971 to December 1999 | Initial estimation history | None |
| January 2000 to December 2009 | Chronological development | 120 |
| January 2010 to October 2026 | Frozen-protocol retrospective audit | 202 |

The whole Assignment 10 sample has been inspected. This is retrospective evaluation. Report 2010-2019, 2020-2021 and 2022-October 2026 separately.

The initial candidate uses expanding estimation and three difference lags. Predeclare 1, 6 and 12 lags and a trailing 240-month window as development sensitivities only. If a different specification is selected, record the development rule and freeze it before the audit. A change motivated by audit results starts a new exploratory study; it does not inherit independent-test status.

## Information timing and revisions

The first implementation is a **frozen-vintage revised-data backtest**. It orders observation months correctly but does not reconstruct what was publicly available at each historical issue date. Its horizon is an observation-step horizon.

A later real-time experiment needs an issue timestamp, per-series available vintage, publication cutoff and a declared target vintage for scoring. FRED defaults to current knowledge about historical observations; its real-time parameters allow retrieval of earlier information sets. [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html)

For a future-month UNRATE forecast issued at the end of calendar month m, month-m CPI and unemployment observations may not yet be available. If the common available inputs stop at m-1, predicting m+1 requires a two-step mapping from that reference month or a separately specified model for uneven release dates. Do not relabel the first experiment as a historical real-time forecast.

For mortgage/Treasury averages, record when all observations needed for the completed-month aggregate were available. Use explicit observed counts and calendar rules; never infer availability from a month-start label. When evaluating real-time performance, freeze whether truth means the initial release or a later specified vintage. FRED supports vintage dates and initial-release output. [FRED observation API](https://fred.stlouisfed.org/docs/api/fred/series_observations.html)

## Metrics and decision rules

The primary metric is RMSE on the declared target level. Also report MAE, mean error, all per-origin errors, candidate coverage and failure counts. Relative improvement is `100 * (1 - RMSE_full / RMSE_reduced)` on identical dates.

Build the scheduled-origin list before fitting. Data-unavailable origins retain a reason in the manifest. If a model cannot fit or yields an invalid forecast, record the failure and use a predeclared persistence fallback for the operational score. Show fallback-inclusive performance across all data-eligible origins, raw-model coverage, and conditional raw-model scores separately. A result based only on successful fits cannot be the headline superiority claim.

For comparative performance uncertainty, a proposed starting method is 5,000 paired stationary-bootstrap resamples, with recorded seed, mean block length six months, and sensitivity lengths three and twelve. Resample all models' error columns together. Report approximate 95% intervals for relative RMSE improvement and paired loss differences.

These are approximate intervals for the observed dependent error sequence. They do not account fully for previous researcher choices, and the stationary bootstrap requires a defensible stability assumption. If regime dependence makes that assumption implausible, keep the interval explicitly exploratory and withhold a confident improvement label. The [arch time-series bootstrap documentation](https://bashtage.github.io/arch/bootstrap/timeseries-bootstraps.html) describes dependent resampling and its stationarity scope. Short period slices receive descriptive metrics and sample counts.

Keep coefficient uncertainty, comparative-performance uncertainty and future-observation prediction intervals distinct. HAC standard errors do not repair omitted dynamics or account for BIC selection uncertainty. Future prediction intervals are a later deliverable requiring prior-only calibration, measured coverage and width, and enough calibration observations.

Proposed practical criteria for an **improvement claim within the named retrospective evaluation**:

1. At least 60 scheduled data-eligible paired audit origins and at least 95% raw candidate forecast coverage.
2. At least 5% RMSE improvement over the matched reduced model, and RMSE no worse than persistence overall.
3. MAE no more than 5% worse than the matched reduced model.
4. The primary six-month-block bootstrap's 95% lower bound on relative RMSE improvement exceeds zero. If either declared block-length sensitivity crosses zero, label the uncertainty inconclusive. If a prespecified period with at least 24 observations shows a negative point improvement, label the finding period-dependent rather than broadly consistent.
5. Reproducibility, chronology, semantic matching and artifact checks pass; every failure remains visible.

The 5% and 95% values are practical proposal thresholds, not universal statistical laws. Freeze them before the audit and do not lower them after seeing the outcome. Report evidence separately for each experiment; success for mortgage rates does not validate CPI-unemployment or catalog-wide coverage.

Use three independent acceptance questions: does the evaluator work correctly, does the model meet its predictive improvement criterion, and can the application present the result accurately? The latter two may have different answers. A scientifically sound negative report can be served as such, while an improved-forecasting milestone remains unmet.

## Diagnostics and interpretation

Add residual autocorrelation checks through 12 months, finite-value/rank/conditioning checks, coefficient and error paths, and prespecified lag/window sensitivity. For the two-equation VECM, inspect transitory roots and identify the imposed common unit root separately from empirical cointegration evidence.

Do not require every diagnostic p-value to exceed 0.05. Non-rejection is not proof of adequacy, and many repeated tests create multiplicity. Strong remaining dependence, unstable dynamics or major period changes require review of the model's interpretation. Audit findings cannot silently trigger favorable retuning.

Retention, significance, predictive improvement and causation answer different questions. A predictor may improve forecasts with lag coefficients of mixed signs. The evaluated-report MVP therefore does not automatically affirm the claimed direction of an effect. Cointegration and Granger-style predictability do not identify a causal effect of a historical event.

## Implementation sequence

Each stage has a concrete exit artifact. Stage numbers are sequencing proposals, not delivery-date commitments or teammate assignments.

| Stage | Work | Exit evidence |
|---|---|---|
| 1 Protocol and reproduction | Freeze profile semantics, partitions, selection rules, failures and thresholds; replay the original pilot; import the separate coursework snapshot | Protocol/config hashes, immutable snapshots, origin manifests, baseline replay receipt |
| 2 Shared evaluator | Implement fit/apply separation, point forecasts, baselines, matched comparisons, failure handling and origin-level output; complete Experiment A | Reproducible development/audit tables, diagnostics and a written scientific outcome |
| 3 Error-correction study | Add explicit monthly-mean rates profile and the B0-B3 comparisons using the same evaluator | Coursework parity plus the separate ECM evaluation and eligibility record |
| 4 Evaluated bundle | Freeze summaries, protocol/data/code identities and semantic validation | Recoverable report bundle; independent metric recalculation and replay |
| 5 Application integration | Add a versioned report contract, lookup route, exact profile mapper, API/client support and UI | Offline/served parity, schema and browser checks, supported/unsupported examples |
| 6 Prospective and broader evidence | Record future outcomes and, separately, reconstruct historical real-time vintages; investigate additional profiles | New explicitly scoped evidence; no automatic promotion of every pair |

Stage 3 can proceed once the evaluator is reliable; it does not require a positive CPI result. Stage 5 may initially expose only the completed, scientifically reviewed profile. A request for implementation should start with stages 1 and 2.

Proposed maintained additions, to be created during implementation:

| Path or area | Responsibility |
|---|---|
| `configs/ere_evaluation/` | Two explicit profile/protocol configurations |
| `ml/src/antagonist_ml/ere/evaluation.py` | Chronological origins, fitted-model application, predictions and scores |
| `ml/src/antagonist_ml/ere/evaluation_models.py` | Persistence, matched ARDL and fixed-spread ECM fitting |
| `ml/src/antagonist_ml/ere/diagnostics.py` | Residual, integration, stability and sensitivity summaries |
| `ml/src/antagonist_ml/ere/evaluation_artifacts.py` | Evaluated-bundle export and validation |
| `ml/src/antagonist_ml/ere/runner.py` | Separate evaluation command/parser; retain the exact old reproduction command |
| `packages/contracts/src/antagonist_contracts/ere_evaluation.py` | New evaluated-report types when report contents are settled |
| Existing ERE service, client, adapter and frontend | Lookup, mapping, validation and rendering for that new type |

Avoid a generalized modeling framework until these two profiles expose a concrete shared need. Reuse existing calendar, hash, error and transport helpers where their semantics fit.

## Report contents and serving

Create immutable research outputs: a protocol, snapshot manifest, origin manifest, per-origin predictions/failures, summary metrics, diagnostics and a run manifest. Record target/predictor formulas and units, aggregation, training cutoffs, transformation and lag choices, model identities, seed, dependency lock and source hashes. Keep origin-level rows outside the compact API payload.

Add a separate operation such as `predictive_evaluation`, with a distinct schema version and bundle loader. The existing [contracts](../../../packages/contracts/src/antagonist_contracts/ere.py) constrain v1/v2 to in-sample results, and v2 parsing drops undeclared fields. Adding RMSE to a service dictionary alone will not safely expose it through the application.

Reuse the immutable loaded-report pattern. The [adapter](../../../services/api/src/antagonist_api/orchestration/ere_adapter.py) shares one ten-second budget across relationship links. Rolling fitting and bootstrap resampling stay offline. Requests look up a published evaluated bundle by an allowlisted semantic profile; missing coverage returns an explicit unavailable or unsupported state.

Profile matching must include direction, target definition, predictor transformation, frequency, horizon and report scope. Pair IDs alone are insufficient: monthly CPI growth and year-over-year inflation have different meanings. A claim's observation dates do not automatically define the evaluation sample. General relationship claims and relationship-specific time bounds require a separate extraction/routing change; the first integration preserves the current factual gate.

Update canonical contracts, the relationship envelope, application coherence validation, schema exports, generated TypeScript, browser runtime guards and UI together. Decide the analysis-envelope compatibility/version change explicitly. Preserve old routes, bundles and defaults for rollback. Existing report hashes establish identity, not scientific validity.

An evaluated panel should show:

- The exact question and scope, followed by a finding such as measured improvement, no measured improvement, period-dependent or inconclusive evidence.
- Full/reduced/persistence RMSE and MAE, percentage-point units, paired gain, origin counts and failures.
- A compact error-by-period comparison and, where justified, approximate performance uncertainty.
- Long-run adjustment evidence in a separate field for the mortgage profile.
- Expandable method, vintage, availability assumptions, diagnostics and reproducibility identities.

These labels describe statistical evidence. Neither the panel nor an LLM-generated discussion summary may convert them into a factual verdict or a causal conclusion. Synthesis prompts and output guards need regression cases for that boundary.

## Verification and release evidence

Scientific implementation checks should prove behavior, especially where incorrect results can look plausible:

1. Changing future observations leaves all earlier predictions, selected lags, transforms and coefficients unchanged.
2. Hand-computable examples verify lag direction, forecast inversion and percentage-point versus percentage-change units.
3. Full/reduced comparisons use identical response dates and the frozen paired design; synthetic failures remain in the origin record and fallback score.
4. Missing interior periods cannot compress time; monthly rate means match raw-data calculations.
5. Reproduction matches the original pilot and the assignment's prescribed fit under their respective conventions and declared tolerances.
6. Simulated stationary, unrelated random-walk and cointegrated series exercise classification and failure handling without assuming every finite-sample test returns the expected p-value.
7. Independent recalculation from stored predictions reproduces every headline metric and denominator.
8. Corrupt hashes, changed protocols, inconsistent windows, wrong transforms and non-finite estimates reject the bundle.

Application checks cover old/new schema coexistence, wrong pair/direction/horizon/units, identity rebinding, unavailable/corrupt reports, timeout/cancellation, response size, offline/served equality and correct browser interpretation. Completed factual results must survive every optional ERE failure. Run the relevant existing ERE contract, client, adapter, integration and frontend suites with the new checks.

Freeze numerical replay tolerances before comparisons, accounting for locked environments; compare identifiers and semantic fields exactly. Test a fresh process loading the published artifact and rehearse rollback. An existing Vertex pipeline success validates the old bundle path, so evaluated-bundle cloud validation is a separate later task.

## Source map

Repository sources used to establish the baseline and extension points:

- [MS4 ERE proposal](PLAN_MS4.md#ere), [status record](STATUS_MS4.md), and [historical method decision](../ms3/ere-method-decision.md).
- [Feature policy](../../../ml/src/antagonist_ml/ere/features.py), [selection](../../../ml/src/antagonist_ml/ere/selection.py), [runner](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/ml/src/antagonist_ml/ere/runner.py), [artifact loader](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/ml/src/antagonist_ml/ere/artifacts.py), and [on-demand acquisition/aggregation](../../../ml/src/antagonist_ml/ere/live.py).
- [ERE service](../../../services/ere/README.md), [routing handoff](../../team/ERE_ROUTING_HANDOFF.md), [contracts](../../../packages/contracts/src/antagonist_contracts/ere.py), and [frontend evidence component](../../../apps/web/features/workspace/ERERelationshipEvidence.tsx).
- [Saved pilot report](../../../artifacts/ere/martin-pilot-2026-11-06/selection/report.json) and [history manifest](../../../artifacts/ere/martin-pilot-2026-11-06/history/manifest.json).

Coursework sources are outside this repository, under the shared school folder: `Dynamic Modeling/Assignment 4/Assignment04_GH.ipynb`; `assignment7/Assignment07_GH.ipynb`; `assignment8/Assignment08_GH.ipynb` and `work/part_c.py`; `assignment9/Assignment09_GH.ipynb` and `work/part_a.py`; and `assignment10/Assignment10.pdf`, `Assignment10_GH.ipynb`, `work/analysis.py`, and frozen raw downloads. They provide methods and recorded examples; the implementation must carry its own required data and provenance.
