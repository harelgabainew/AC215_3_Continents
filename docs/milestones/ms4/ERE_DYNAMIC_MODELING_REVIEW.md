# ERE through the lens of Dynamic Modeling

**Review date:** November 29, 2026  
**Reviewed source:** `95c8ec376568dba8a514045e1c4b651d6b41eb9b` (`main`)  
**Status:** Technical and statistical review for Harel; recommendations are proposals, not team decisions.  
**Scope:** Economic Relationship Engine (ERE), including the original notebook, packaged model, frozen and on-demand services, application routing, contracts, frontend interpretation, preserved data, and relevant Dynamic Modeling coursework.

This report treats “ERA” in the request as ERE, the name used in this repository. It complements the existing [ERE Dynamic Modeling plan](ERE_DYNAMIC_MODELING_PLAN.md). That plan has been preserved unchanged. No production code, model policy, frontend, deployment, or historical audit decision was changed for this review.

## 1. Main assessment

ERE currently answers a narrow statistical question:

> After accounting for a target series' own recent history and a fixed set of other economic indicators, does a predictor's lag block survive an in-sample regression-selection procedure?

That is a legitimate descriptive modeling operation. It is not yet an evaluated forecasting system, a cointegration model, a test of the direction of an economic effect, or a causal explanation of the user's particular event.

From a Dynamic Modeling perspective, the implemented core is a **single-equation autoregressive distributed-lag-style regression**, estimated by ordinary least squares (OLS). It automatically chooses levels or one-period percentage changes using ADF tests, chooses a common lag order using BIC, and removes entire predictor blocks using backward BIC selection. The target's own lags always remain. Both frozen v1 and on-demand v2 use this core.

The main findings are:

1. **The preserved result is reproducible.** Replaying the original seven-series snapshot with current code produced a JSON report exactly equal to the preserved report, including coefficients and BIC. The chosen model has three monthly lags and removes CPI, oil prices, and retail sales. Industrial production, the policy rate, and business loans remain.
2. **The principal scientific gap is evaluation and model adequacy.** There is no out-of-sample forecast comparison, prediction interval calibration, or causal identification. A new descriptive residual check finds autocorrelation through 12 months: Breusch–Godfrey LM p = **0.01388**. This needs investigation before treating the model as an adequate forecasting specification.
3. **The particular greedy search did not miss a better model in its declared candidate family.** An exhaustive check of all 384 combinations of common lag order and predictor subset on the same transformed sample found the same winner. That is an in-sample search check, not predictive validation.
4. **On-demand coverage is broader than its economic interpretation.** Its mapper passes series IDs rather than the factual claims' exact transformations. ADF can therefore choose a different quantity from the one the user discussed. The result must be presented as a separately defined historical model.
5. **Frequency support needs qualification.** Quarterly and annual calendars exist in code, but the default annual window has only 26 completed years at this review date and fails the 60-observation minimum. The weekly mortgage/daily Treasury pair from Assignment 10 is rejected by the current resolver. Generic stock/flow aggregation is also different from that assignment's monthly-mean construction.
6. **The recent pull did not replace the statistical selector.** Since the preserved pre-pull revision, the ERE changes concern waiting budgets and presentation; `features.py`, `selection.py`, and the ERE contract/mapping files are unchanged. The broader on-demand feature was already present before that pull.

My assessment is to retain the reproducible descriptive baseline and develop the existing plan's two separate studies: matched CPI–unemployment forecast evaluation, then a mortgage–Treasury error-correction study. Neither study should be presented as already implemented or successful.

## 2. Evidence and limits of this review

The report distinguishes four evidence classes:

| Evidence | What was checked | What it establishes |
|---|---|---|
| Current implementation | Source, configuration, contracts, tests, UI text and Git history at the revision above | What the code is designed to do |
| Fresh local execution | 43 modeling tests; 118 service/artifact/contract tests; pilot replay; numerical audit and aggregation probes | Offline behavior and reproducibility in this checkout |
| Preserved historical evidence | November 6 pilot and notebook parity; November 9 cloud pipeline record; saved coursework outputs | What those dated records support |
| Methodological assessment | Reasoning from the code, data and primary statistical documentation | Limitations and proposed next steps, not measured improvement |

No new FRED history was downloaded, no live argument was sent through Jev, and no cloud ERE endpoint or deployed bundle was checked in this review. The web was used to verify statistical documentation and FRED series semantics. The on-demand tests use mocked provider responses. The coursework results below were read from saved outputs, not rerun.

Fresh local audit files are under [`artifacts/ere/dynamic-modeling-review-2026-11-29/`](../../../artifacts/ere/dynamic-modeling-review-2026-11-29/). This is an ignored local artifact directory, not a claim that those files are published to GitHub. Important numbers are included in this report so it remains understandable without that directory.

## 3. Where ERE sits in the application

```mermaid
flowchart TD
    A[User argument] --> B[Jev extracts statements and links]
    B --> C[Ground each eligible factual statement to FRED]
    C --> D[Fetch observations and verify facts independently]
    D --> E{Relationship factual gate passed?}
    E -->|No| F[Keep factual results and explain blocked context]
    E -->|Yes| G{ERE configured and mapping supported?}
    G -->|No| H[Keep factual results and explain unavailable context]
    G -->|Frozen v1| I[Validate exact metric pair and return loaded report]
    G -->|On-demand v2| J[Fetch historical series, aggregate, transform and fit]
    I --> K[Attach statistical context to the relationship]
    J --> K
    K --> L[Display selection result, scope and limitations]
```

The factual verdict and the relationship model answer different questions. Correct CPI and unemployment statements do not establish that one caused the other. Conversely, an unavailable ERE service must not erase completed factual verification.

The [adapter](../../../services/api/src/antagonist_api/orchestration/ere_adapter.py) only enriches relationships whose factual gate is `passed`. Mapping refusals and service failures become relationship metadata. The relationship's substantive validity remains unassessed; the ERE attachment does not become a new factual verdict.

The two routes differ substantially:

| Aspect | Frozen v1 | On-demand v2 |
|---|---|---|
| Endpoint | `/api/v1/relationships/analyze` | `/api/v2/relationships/analyze` |
| Data/model at request time | Returns a precomputed, validated bundle | Retrieves historical observations and fits a new model |
| Pair | Exact monthly CPI growth → UNRATE level profile | Distinct supported catalog series |
| Model | ADF + common-lag BIC + backward block selection | Same procedure, with frequency handling |
| Window | Fixed fitted pilot sample | Application default: January 2000 to latest complete period; actual overlap can be shorter |
| Claim dates | Must lie inside fitted scope, but do not select a new fit | Not passed as the estimation window |
| Provenance | Snapshot/run/report identities and validated immutable files | Vintage and fit metadata; no immutable raw snapshot/run bundle created by this path |
| Reuse | Loaded once; identical requests may share a result within one analysis | No history/fit cache; each request fits again |
| Evaluation meaning | In sample | In sample |

The [frozen service](../../../services/ere/src/antagonist_ere/main.py) checks bundle validity at startup. Missing or invalid artifacts make readiness false. The health endpoint only establishes that the process responds. The v2 readiness endpoint checks whether a FRED credential is configured; it does not perform an acquisition or prove that a particular pair can fit.

The [Vertex pipeline](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/services/ere/vertexpipeline/README.md) runs **snapshot → select → validate**. It produces a new bundle; promotion is separate. The preserved cloud record describes a successful pipeline and bundle loading. That workflow is reproducible model packaging, not held-out evaluation or continuous model learning.

## 4. The statistical model, step by step

### 4.1 The variables and the equation

Let the raw target be \(Y_t\), the claim predictor be \(X_t\), and other indicators be \(Z_{1t},\ldots,Z_{mt}\). After transformation, write them as \(y_t,x_t,z_{jt}\). For candidate lag order \(p\), ERE fits:

\[
y_t = c + \sum_{i=1}^{p}\phi_i y_{t-i}
      + \sum_{i=1}^{p}\beta_i x_{t-i}
      + \sum_{j=1}^{m}\sum_{i=1}^{p}\gamma_{ji}z_{j,t-i}
      + \varepsilon_t.
\]

This explains why it is a dynamic model: the response at one period depends on earlier observations, including its own history. If the response is August unemployment, lag 1 is July, lag 2 is June, and so on. It contains no contemporaneous predictor \(x_t\).

The equation is fit for one target only. ERE does not fit separate equations for CPI, policy rates and the remaining variables, so it is not a full VAR. Nor does it include an explicit long-run equilibrium term, so it is not an ECM/VECM. It has an intercept, but no explicit deterministic trend, seasonal dummies, structural breaks, regime changes, nonlinear terms or volatility model.

“ARDL-style” is more precise than claiming a general ARDL implementation: every included series receives the same lag order, predictor lags begin at 1, and whole blocks are selected. There is no separate lag search for each variable or ARDL bounds test.

### 4.2 Validate the calendar and numerical inputs

The [feature preparation](../../../ml/src/antagonist_ml/ere/features.py) requires ordered, unique period-start dates, a complete model calendar, finite numeric observations, nonconstant series, and at least 60 raw periods. An interior missing period or value causes rejection. It does not interpolate or silently compress missing months.

This is a meaningful improvement over a generic `dropna()` workflow. If March disappears and April is treated as the next row after February, a one-row lag would no longer mean one month. The packaged code prevents that at the **model-calendar** level. Native-frequency aggregation has additional qualifications discussed in section 7.

### 4.3 Select a transformation using ADF

For each series separately:

1. Run an augmented Dickey–Fuller test on the level.
2. Use a constant, no deterministic trend, and AIC selection of the ADF augmentation lags.
3. If the level p-value is below 0.05, keep the level.
4. Otherwise apply one-period percentage change:

   \[
   g_t=100\left(\frac{Y_t}{Y_{t-1}}-1\right).
   \]

5. Retest that transformed series. If its p-value is still at least 0.05, reject the diagnostic. There is no second differencing attempt or alternative transformation search.

The percentage transformation requires positive denominator observations. A constant, invalid, nonfinite or untestable series also stops the fit. If any variable changes to percentage growth, one leading row is removed from the entire frame so all variables remain aligned.

**The ADF lag count and the final regression lag count are different choices.** ADF uses AIC and the library's default maximum-lag rule; the predictive regression later considers 1–6 lags using BIC. The package records ADF p-values and transformation choices, but does not retain each ADF test's selected lag count, test statistic, critical values or effective test sample in the report.

ADF's null is a unit root. Rejection is evidence against that null under the chosen specification; a p-value is not the probability that a series is stationary. Non-rejection does not prove a unit root. The constant/trend specification and augmentation lag choice matter. See the [statsmodels ADF documentation](https://www.statsmodels.org/stable/generated/statsmodels.tsa.stattools.adfuller.html).

The function name `prepare_stationary` should therefore be read as an implemented screening policy, not a guarantee that the transformed joint process is stable in every relevant sense.

### 4.4 Construct one common comparison sample

The code constructs up to six lags for **every** variable and removes six leading rows before comparing candidate models. Every candidate, including the one-lag model, then uses the same response dates.

For the seven-series pilot:

- 309 original months: January 2000–September 2025.
- One transformation warmup month: 308 aligned transformed rows.
- Six common lag warmup months: **302 fitted rows**, August 2000–September 2025.

Selecting three lags does not add back three earlier rows. This deliberate common-sample rule makes the BIC comparisons interpretable within the same response, units and observations.

The largest candidate has \(1+7\times6=43\) coefficients. Rank and residual-degree-of-freedom checks apply before and during fitting. A minimum of ten residual degrees of freedom is an engineering floor, not a guarantee of statistical power or reliable extrapolation.

### 4.5 Choose a common lag order by BIC

The [selector](../../../ml/src/antagonist_ml/ere/selection.py) fits the full set of variables at lag orders 1, 2, 3, 4, 5 and 6, then chooses the lowest BIC. Exact ties favor fewer lags.

For a model with an intercept, statsmodels uses:

\[
\mathrm{BIC}=-2\widehat\ell+k\log n,
\]

where \(\widehat\ell\) is the fitted log likelihood, \(k\) is the number of regression coefficients including the intercept, and \(n\) is the number of observations. Lower is better within the comparison. [Statsmodels OLS BIC definition](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.OLSResults.bic.html)

BIC trades fit against parameter count. It is neither a forecast-error score nor a p-value. Its numerical value is not a universal quality scale, and values from different target definitions, samples or units should not be treated as directly comparable rankings.

### 4.6 Remove whole predictor blocks

At the chosen lag order, ERE tries removing each non-target variable's complete lag block. It accepts the removal yielding the lowest BIC only when that BIC is strictly below the current model's value. It repeats until no single-block removal improves BIC.

The target's own history cannot be removed. Individual lags cannot be removed independently. A removed predictor is not added back. The common lag order is not reconsidered after removing variables. Exact ties between removal candidates follow the declared variable order.

This is a greedy, two-stage search, not a general guarantee of globally optimal subset selection. However, the fresh exhaustive audit of the preserved pilot found its result is also the minimum among all \(6\times2^6=384\) common-lag/subset candidates with the same transformed data and protected target block. It does not establish optimality over arbitrary lag structures, transformations or model families.

### 4.7 What a completed result means

The underlying selection report explicitly says:

```text
operation          = predictor_selection
evaluation_mode    = in_sample
causal_status      = not_established
direction_status   = not_assessed
uncertainty_status = not_evaluated
```

Retention means that the predictor remains in this selected model. Removal means that this procedure preferred a model without its block. Neither establishes a general absence or presence of economic causation, statistical significance after selection, the sign of the asserted effect, or useful future forecasts.

## 5. The actual preserved CPI–unemployment result

### 5.1 Data and transformations

The [pilot configuration](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/configs/ere_pilot.yaml) and [preserved report](../ms3/evidence/ere-stage1-2026-11-06/selection-report.json) define seven monthly histories, with FRED vintage **November 5, 2026**. The modeled observations stop in September 2025; the later vintage describes the revised historical information used, not a longer fitted sample.

| Variable | Series | Level ADF p | Transformation used | Final ADF p | Selected role |
|---|---|---:|---|---:|---|
| Unemployment | UNRATE | 0.037094 | Level, percent | 0.037094 | Target lags always retained |
| Consumer prices | CPIAUCSL | 0.996304 | Monthly percentage change | 0.020354 | Removed |
| Industrial production | INDPRO | 0.242614 | Monthly percentage change | 4.24e-25 | Retained |
| Policy rate | FEDFUNDS | 0.003666 | Level, percent | 0.003666 | Retained |
| Retail sales | RSAFS | 0.991653 | Monthly percentage change | 0.000263 | Removed |
| Business loans | BUSLOANS | 0.942909 | Monthly percentage change | 4.15e-9 | Retained |
| Oil price | MCOILWTICO | 0.032197 | Level, dollars per barrel | 0.032197 | Removed |

Several screening results are fairly close to 0.05. They do not establish that the same transformations would be selected in another window or vintage. In particular, the choice to model UNRATE in levels is an observed result of this full-sample screening policy, not an immutable property of unemployment.

### 5.2 Lag and block selection

| Full-model lag order | BIC | Fitted observations |
|---:|---:|---:|
| 1 | 585.007932 | 302 |
| 2 | 518.677280 | 302 |
| **3** | **505.477146** | **302** |
| 4 | 528.801052 | 302 |
| 5 | 562.028175 | 302 |
| 6 | 594.337289 | 302 |

| Backward step at three lags | BIC |
|---|---:|
| All seven series | 505.477146 |
| Remove CPI | 489.258312 |
| Remove oil price | 473.073732 |
| Remove retail sales | **470.450215** |

The final equation, rounded for readability, is:

\[
\begin{aligned}
u_t={}&0.158383
+0.486457u_{t-1}+0.551690u_{t-2}-0.063324u_{t-3}\\
&-0.169876g^{IP}_{t-1}+0.012869g^{IP}_{t-2}-0.189991g^{IP}_{t-3}\\
&-1.359040r_{t-1}+2.194012r_{t-2}-0.841233r_{t-3}\\
&+0.363861g^{L}_{t-1}-0.294397g^{L}_{t-2}-0.045447g^{L}_{t-3}
+\varepsilon_t.
\end{aligned}
\]

Here \(u\) is the unemployment-rate level, \(r\) the federal funds rate level, and \(g^{IP},g^L\) monthly percentage growth in industrial production and business loans. The equation has 13 coefficients including its intercept, leaving **289 residual degrees of freedom**.

For scale: the coefficient −0.169876 describes a conditional association between a one-percentage-point increase in the previous month's industrial-production growth and approximately −0.170 percentage points of the current unemployment rate, with the other regressors fixed. That is a regression interpretation, not an identified effect of an intervention. The mixed lag signs, persistence and feedback possibilities make a simple positive/negative relationship label inadequate.

### 5.3 Does removal mean CPI adds literally nothing?

No. A new matched, in-sample calculation adds the three CPI lags to the final selected model, keeping the sample and other terms fixed:

| Model | Sum of squared residuals | BIC |
|---|---:|---:|
| Selected model | 65.661912 | 470.450215 |
| Selected model + three CPI lags | 64.357668 | 481.522487 |
| UNRATE-only, three lags | 123.991350 | 611.035589 |

CPI slightly reduces training residual error, as adding regressors to OLS generally can, but its fit improvement does not offset the BIC penalty. This makes “not retained under BIC” more exact than “no relationship.” The own-history comparison suggests substantial in-sample contribution from the retained indicators, but it is still not an out-of-sample benefit.

The original removal path and this final-model-plus-CPI comparison have different conditioning sets. Their BIC differences should not be conflated.

### 5.4 Fresh residual and dynamics audit

The current production report stores residual variance and condition number. For this review I reconstructed the selected OLS model and ran additional diagnostics offline:

| Check | Result | Interpretation |
|---|---:|---|
| Report replay | Exact JSON equality; maximum coefficient difference 0; BIC difference 0 | Current implementation reproduces this preserved input/output |
| Training residual RMSE | 0.466287 percentage points | Fit error on observations used for selection and estimation |
| Residual standard error | 0.476659 percentage points | Uses the residual degrees-of-freedom adjustment; not a prediction interval |
| Condition number | 211.133874 | Scale-sensitive numerical diagnostic; not a pass/fail conclusion by itself |
| Breusch–Godfrey, 12 lags | LM 25.206231; p = **0.013875**; F-version p = 0.016984 | Evidence of remaining residual serial dependence under the test assumptions |
| ARCH LM, 12 lags, 13-parameter adjustment | p = 0.999682 | This particular test does not reject its null; it does not prove constant variance |
| Sum of target AR coefficients | 0.974823 | Strong persistence in the fitted target dynamics |
| Conditional AR transition-root moduli | 0.982412, 0.602873, 0.106918 | Below one for this fitted target equation, conditional on predictor paths |

The roots here solve the autoregressive companion/transition polynomial. This convention puts stability inside the unit circle; it must not be confused with the reciprocal lag-polynomial-root convention. It is not a stability test of a full multivariate economic system.

Breusch–Godfrey tests residual autocorrelation using lagged residuals in an auxiliary regression. Its rejection is a model-diagnostic finding, not a causal test. These p-values are exploratory checks after model selection, not selection-adjusted inference. [Statsmodels diagnostic definition](https://www.statsmodels.org/stable/generated/statsmodels.stats.diagnostic.acorr_breusch_godfrey.html)

Residual error is also uneven across time:

| Response period | Months | In-sample residual RMSE, percentage points | Share of total squared residuals |
|---|---:|---:|---:|
| August 2000–December 2019 | 233 | 0.314304 | 35.05% |
| January 2020–December 2021 | 24 | 1.248012 | **56.93%** |
| January 2022–September 2025 | 45 | 0.342013 | 8.02% |

These are residuals from one model fitted across the whole sample. They are **not** rolling forecasts or independent test errors. They show why aggregate model fit can conceal period dependence and why the existing plan's separate pandemic/post-pandemic reporting matters.

The scientific implication is to investigate omitted dynamics and stability, then evaluate predictions chronologically. Merely adding HAC standard errors would change estimated coefficient uncertainty; it would not eliminate residual dependence, repair endogenous regressors, or establish predictive accuracy. [Statsmodels robust-covariance options](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.RegressionResults.get_robustcov_results.html)

## 6. Claim meaning, model meaning and causality

### 6.1 Frozen v1 has an explicit semantic boundary

The [frozen mapper](../../../packages/contracts/src/antagonist_contracts/ere_mapping.py) requires one resolved premise and conclusion in the supported positive asserted-inference structure. It checks the factual verification specification, not just the prose label.

For this profile, the premise must be an explicit **adjacent-month percentage change in CPIAUCSL**, and the conclusion a **comparison of UNRATE levels**. Ambiguous alternatives, other series, inappropriate transforms, different scales and unsupported periods are rejected. Ordinary year-over-year inflation is not relabeled as monthly inflation.

The distinction is mathematical:

\[
\pi_t^{MoM}=100(CPI_t/CPI_{t-1}-1),\qquad
\pi_t^{YoY}=100(CPI_t/CPI_{t-12}-1).
\]

They are different regressors with different temporal structure. A result about one cannot automatically validate a statement about the other. A claim window inside the frozen sample is an eligibility condition, not an event-specific fit or a test that the claimed change caused another change during those dates.

### 6.2 On-demand v2 changes the question more freely

The historical mapper also requires a supported one-premise/one-conclusion structure, distinct resolved FRED series, and no unresolved temporal or grounding fields. Predictive links are explicitly excluded. It then sends **predictor ID and target ID**, with relationship identities. It does not transmit the factual check's complete transformation, units, horizon or event window as a model specification.

Consequently, a factual statement about a year-over-year change can lead to a model of that underlying series in levels or one-period growth, depending on ADF. A target mentioned as a change can be modeled as a level, or vice versa. This is observable in the mapper and contract, not a speculative model failure.

That behavior is coherent if the product promises “additional historical context for these two series.” It is insufficient for “we tested this exact economic relationship.” An explicit profile must bind the target formula, predictor formula, direction, frequency, horizon, window and aggregation before making the latter promise.

The [routing handoff](../../team/ERE_ROUTING_HANDOFF.md) already separates broad historical relationships from future/event-specific work. It does not authorize inventing factual premises for a relationship that has none.

### 6.3 Dynamic dependence is not causal identification

Including lags prevents the model from using contemporaneous regressors, but does not establish an exogenous intervention. Economic indicators can respond to common shocks, anticipate outcomes, reflect policy responses, and proxy for omitted variables. Calling the remaining indicators “controls” does not establish a valid causal adjustment set.

The current selector does not run a formal joint restriction test of the predictor block, and BIC retention should not be reported as such. Even a properly specified Granger-style predictability test would answer a conditional temporal-prediction question, not automatically identify a causal intervention. The distinction between a VAR equation's restriction tests and structural models is reflected in the [statsmodels VAR guide](https://www.statsmodels.org/stable/vector_ar.html#granger-causality).

Effect direction is also unresolved. Several lag coefficients can have different signs. A short-run response, a cumulative multiplier and a long-run response are different quantities and require explicit assumptions. A coefficient or lag sum from this selected equation should not be converted into a verdict that a historical “because” statement is true.

## 7. On-demand data handling: strengths and important limits

### 7.1 What the service actually acquires

The [on-demand service](../../../services/ere/src/antagonist_ere/live.py) accepts a target and predictor plus optional start/end dates. The standalone start defaults to January 1, 2000. The application request supplies the pair without overriding those dates.

Each request uses a common FRED vintage based on the current date in `America/Chicago`, requests native observations, and includes the five pilot controls unless a control is already the target or predictor. These controls are INDPRO, FEDFUNDS, RSAFS, BUSLOANS and MCOILWTICO. They are fixed economic candidates, not a target-specific control-selection rationale.

Acquisition is concurrent, bounded and parsed defensively. It checks vintage consistency, finite values, unique ordered observation dates, response size and counts; it does not silently accept an incomplete page. Daily histories are split into bounded requests. These are useful data-integrity protections.

The history is aligned to complete calendar periods. Then the service trims to the common first/last usable aggregated observation and reindexes onto the full model calendar. Interior missing periods remain missing and are rejected. Different reporting delays can shorten the sample even when a calendar period is complete.

### 7.2 Calendar frequency is chosen before estimation

The resolver chooses the coarsest native frequency of the target and predictor. Monthly, quarterly and annual model calendars are implemented. It does not upsample a slow series to a faster frequency.

| Pair example | Model-calendar decision | Consequence |
|---|---|---|
| Monthly + monthly | Monthly | Original pilot-style setting |
| Monthly + quarterly | Quarterly | Monthly inputs and controls are aggregated |
| Quarterly + annual | Annual | Subject to the same minimum sample requirement |
| Weekly mortgage + daily Treasury | Weekly, then rejected | No supported weekly model calendar |
| Semiannual + annual | Annual | Aggregation can be defined |
| Semiannual + monthly | Semiannual, then rejected | No supported semiannual model calendar |

The 60-observation minimum means five years at monthly frequency, fifteen at quarterly frequency, and sixty at annual frequency. Six lags likewise mean six months, six quarters, or six years. These are economically different memory lengths despite sharing the same integer parameter.

**Confirmed annual limitation:** on November 29, 2026 the default complete annual window is January 2000–December 2025: 26 observations before warmups. It cannot pass the 60-period minimum. Earlier standalone dates do not solve this for the current full variable set: the pinned catalog dates RSAFS to 1992, and that series remains part of the input set either as a control or a selected pair member. There are at most 34 completed years through 2025 on that support. The sample is formed before backward selection can remove any short-history control.

Thus annual support in the enum/schema is not evidence of a usable annual fitted result with current controls and history. This is a coverage limitation, not evidence that the service fabricates successful annual fits.

### 7.3 Stock/flow labels do not fully specify economic aggregation

The [aggregation implementation](../../../ml/src/antagonist_ml/ere/live.py) uses the last nonmissing observation for `stock` and the sum for `flow`. Already matching native frequencies are passed through on normalized period-start dates. Monthly-to-quarterly/yearly and quarterly/semiannual-to-yearly aggregation requires the expected number of nonmissing native observations.

Simple probes confirm that monthly values 100, 110, 120 become **120** as a quarterly stock or **330** as a quarterly flow. Those are different quantities from the arithmetic mean **110**.

There are three scientific qualifications:

- Rates and prices often need a specified mean or endpoint definition; the stock label alone does not choose the right question. Assignment 10 explicitly uses monthly means.
- Indexes are not additive physical quantities. The pinned catalog labels INDPRO as a flow, so downsampling sums its index observations. For complete fixed-length blocks, sum and mean differ by a constant, and their percentage-growth rates coincide; that does not make the displayed aggregate an ordinary index level.
- Annualized flows need unit-aware conversion. GDP is published quarterly at a seasonally adjusted annual rate; summing four such levels does not directly yield the ordinary annual GDP level. The current generic aggregator does not implement that unit conversion. [FRED INDPRO definition](https://fred.stlouisfed.org/series/INDPRO), [FRED GDP units](https://fred.stlouisfed.org/series/GDP)

Native daily/weekly completeness is less strict than model-period completeness. A probe with weekly observations `[1, missing, 3, missing, missing]` inside January returns **3** for a monthly stock. This is the last available nonmissing observation, not necessarily an actual end-of-month observation. For daily/weekly flows, checking missing values among returned rows does not independently establish that every expected native timestamp was returned. A profile needs an explicit expected-calendar and missing-observation policy.

There is also a metadata-vintage issue to reconcile before broader use: the pinned catalog inspected here identifies INDPRO as `Index 2017=100`, while the live FRED page inspected for this review says `Index 2022=100`. No fresh series was acquired to measure any numerical consequence. A pure positive rebasing cancels in percentage growth, but metadata changes and historical revisions still need explicit provenance; the pinned metadata should not be assumed identical to today's provider description.

### 7.4 Observation time is not information availability

The raw month label indicates the period measured, not necessarily when its value was published. Using \(X_{t-1}\) to explain \(Y_t\) does not prove that \(X_{t-1}\) was known at a hypothetical forecasting issue date. The preserved pilot uses one later vintage of the whole historical sample.

FRED's real-time parameters specify when information was known; current-vintage data can include revisions to earlier observations. A real-time forecasting study needs issue timestamps, release availability, per-origin vintages and a declared target vintage for scoring. A fixed-vintage chronological study can still be useful, but must be called a revised-data retrospective evaluation. [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html)

### 7.5 Operational settings do not change the statistical claim

The API has a shared ERE-stage waiting budget across eligible links: default **10 seconds**, configurable through `ERE_TIMEOUT_SECONDS` up to **120 seconds**, also limited by the enclosing request deadline. The service acquisition budget defaults to **8 seconds**, configurable up to **110 seconds**. Two on-demand fits can occupy the service's local semaphore at once. The numerical fit runs in a threadpool; no separate explicit fit timeout is defined there.

Longer waits can improve completion coverage, but cannot improve the scientific evidence in a completed result. The checked-in ERE Cloud Run request timeout defaults to 30 seconds, so budgets need coordinated configuration. The checked-in dev stacks do not enable the ERE/API on-demand switches. That is a configuration observation, not a fresh measurement of the deployed environment.

## 8. What the UI and contracts expose

The current [frontend component](../../../apps/web/features/workspace/ERERelationshipEvidence.tsx) translates retention into **“Pattern found”** and removal into **“No pattern found.”** It describes the predictor's past values as helping explain the target, while providing limitations and expandable model details.

There are useful safeguards: the text states that the fit is historical, not proof of cause, and does not test the claim's specific dates. Expanded details distinguish retention from a significance test and effect direction. The negative state says it does not prove there is no link.

Nevertheless, the headline is broader than the exact result. “Predictor retained in this historical model” and “Predictor not retained in this historical model” would be more precise. The headline also uses raw series titles, while transformed measures appear in details. “Consumer Price Index helped explain Unemployment Rate” can conceal whether the actual variables were CPI growth and unemployment growth or levels. These are proposed wording changes, not edits made in this review.

The [application contract](../../../packages/contracts/src/antagonist_contracts/ere.py) intentionally carries different detail for the two paths:

| Information | Frozen attachment | On-demand application attachment |
|---|---|---|
| Fit sample, lags, retained predictors | Yes | Yes |
| Metric transformations | Exact frozen metric definitions | Transform list for all variables |
| Vintage | Yes | Yes |
| Run/snapshot/report identities | Yes | No immutable equivalents |
| BIC and removal history | Yes | Dropped by compact fit parsing |
| ADF p-values and coefficients | Not exposed by frozen result type | Full service response has them; application parsing drops them |
| Forecast errors or calibrated intervals | No | No |

The service's v2 result dictionary is richer than the application's `EREHistoricalFit`. The latter uses `extra="ignore"` and only emits declared fields. Adding RMSE to a service dictionary would therefore not create a supported forecast-evaluation feature. Canonical contracts, API parsing, exported schemas, generated frontend types, runtime guards and presentation would all need a coordinated new operation or report type.

## 9. Dynamic Modeling assessment: what is sound and what is missing

| Topic | Present strength | Remaining scientific issue |
|---|---|---|
| Temporal structure | True period lags and protected own-target history | No evaluated horizon or issue-time information set |
| Calendar integrity | No compressed interior model-calendar gaps | Native aggregation completeness and units need explicit profiles |
| Stationarity | Explicit, reproducible ADF screening | Binary threshold, constant-only specification, no joint/long-run analysis; meaning can change with the window |
| Model selection | Common-sample BIC and complete lag blocks | No predictive validation; selection uncertainty unquantified |
| Numerical validity | Rank, finite-value and degrees-of-freedom checks | Near-collinearity and stability require interpretation beyond rank |
| Residual diagnostics | Variance and conditioning stored | Residual autocorrelation is present in the audited pilot; diagnostics are not a serving gate |
| Economic meaning | Frozen profile precisely defined | Broad v2 pairs and fixed controls lack equally precise semantic profiles |
| Reproducibility | Strong frozen snapshot and bundle identities | On-demand requests do not persist equivalent immutable research evidence |
| Causal boundaries | Explicitly not established | No design identifying an intervention or event-specific effect |

### 9.1 Forecast evaluation is the first major missing layer

Fitting past observations with lagged inputs is not enough to measure forecasting performance. A future-response observation must remain unseen when its prediction is generated. Transform selection, lag selection and block selection must either be frozen by protocol or recomputed using only each training window.

Running the present ADF/BIC procedure once on the full sample is valid for its declared in-sample task. Reusing those full-sample choices as though they were made at every historical forecast origin would leak future information into a forecast evaluation.

A rolling-origin design fits on earlier observations, records a forecast, then advances. It should include realistic simple baselines. [Hyndman and Athanasopoulos, time-series cross-validation](https://otexts.com/fpp3/toolbox.html#time-series-cross-validation)

### 9.2 Transformation should follow the economic question

For example, unemployment moving from 4% to 5% is a **one-percentage-point** rise and a **25% relative increase**. The current automatic percentage-change policy can choose the latter when a rate level fails its ADF screen. Those quantities are not interchangeable.

A fixed scientific question should bind its target definition before fitting. ADF, plots, alternative unit-root tests and residual checks can then inform whether the proposed model is defensible. They should not silently redefine the outcome being evaluated. If a differenced-rate candidate is considered, specify its units and how predictions return to the intended target level.

Likewise, differencing or percentage-transforming two related series can discard a long-run equilibrium relation. A univariate transformation test alone does not ask whether a stationary combination of their levels exists.

### 9.3 Residual and stability evidence needs a declared role

The new autocorrelation result does not prove that every coefficient is useless. It does undermine a simple claim that the selected lag structure has exhausted the temporal information in the residuals. With lagged outcomes, serially correlated errors can also threaten the usual regressor/error conditions, so robust standard errors are not a universal repair.

Before a stronger interpretation, inspect residual time plots and autocorrelation, examine predeclared lag/window sensitivities, assess coefficient stability, and record how diagnostics affect eligibility or interpretation. A non-rejected diagnostic is not proof of adequacy, and repeated diagnostic searches should not become an unrecorded path to a preferred answer.

The near-unit conditional AR root indicates persistent fitted dynamics. It does not by itself prove a unit root or imply an exact half-life for the multivariate economic relationship. Long-run multipliers with denominators near \(1-\sum\phi_i\) can be sensitive to specification and parameter uncertainty; the application currently does not calculate or validate them.

## 10. Direct connections to your Dynamic Modeling coursework

The existing plan already identifies the right transfer: use the coursework to improve the **question, evaluation design and diagnostics**, rather than importing notebook code as production functionality.

| Coursework topic | Application to ERE |
|---|---|
| Assignment 4: transformations and residual analysis | Separate economic variable definitions from unit-root screening; diagnose unexplained dynamics |
| Assignment 7: repeated estimation | Refit at successive forecast origins under an explicit expanding/rolling rule |
| Assignment 8: autoregressive baselines and added indicators | Measure incremental predictive value against a matched own-history/reduced model; report regime dependence |
| Assignment 9: information timing and overlapping outcomes | Enforce target availability and chronological evaluation; avoid treating dependent forecast errors as independent |
| Assignment 10: cointegration and error correction | Create a separate, economically defined mortgage–Treasury profile with monthly means and a lagged spread |

The broad mapping above follows the [existing plan](ERE_DYNAMIC_MODELING_PLAN.md). For this review, the Assignment 8 and 10 notebook/code excerpts and saved numerical outputs were additionally inspected directly.

### 10.1 Assignment 8 gives a concrete warning about aggregate gains

The saved `assignment8/results/c_oos_summary.csv` reports the following payroll-growth comparison for the standard training design:

| Evaluation slice | AR4 RMSE | AR4 + claims RMSE |
|---|---:|---:|
| All test quarters | 3.407194 | 1.821999 |
| Excluding 2020–2021 | 0.198541 | 0.305240 |
| 2022 onward | 0.193304 | 0.456895 |

The indicator improves the aggregate result while worsening the non-pandemic and later slices. These are saved **coursework** results, not ERE forecast results. They explain why one overall score would be insufficient, especially given the ERE pilot's concentration of residual error in 2020–2021.

### 10.2 Assignment 10 asks a different dynamic question

The notebook aggregates MORTGAGE30US and DGS10 separately to arithmetic monthly means, producing 667 monthly rows from April 1971 to October 2026. It constructs the prespecified spread:

\[
e_t=m_t-r_t,
\]

where both rates are measured in percent, so the spread is in percentage points. A mortgage equation can then take the form:

\[
\Delta m_t=c_m+\alpha_m e_{t-1}
+\sum_{i=1}^{3}a_i\Delta m_{t-i}
+\sum_{i=1}^{3}b_i\Delta r_{t-i}+\epsilon_{mt}.
\]

A companion Treasury equation estimates its adjustment and short-run dynamics. The lagged spread represents a possible correction toward a long-run relationship, allowing a nonzero equilibrium mean through the deterministic specification. This is a different mechanism from ERE's current independent levels-or-percentage-growth screening.

In a general VECM, the long-run coefficient matrix factors as \(\Pi=\alpha\beta'\); short-run differences and the long-run relation have separate roles. Deterministic terms inside and outside that relation must be specified deliberately. [Statsmodels VECM guide](https://www.statsmodels.org/stable/vector_ar.html#vector-error-correction-models-vecm)

The saved coursework summary reports:

- Mortgage spread-adjustment coefficient: **−0.053093**, HAC p = **0.013227**.
- Treasury spread-adjustment coefficient: **0.009693**, HAC p = **0.724542**.
- Twelve-lag Treasury-equation residual BG p = **0.002109**; mortgage-equation p = **0.235813**.

The first coefficient is compatible with mortgage adjustment in that fitted specification: a one-percentage-point larger lagged spread is associated with about −0.053 percentage points in the next monthly mortgage change, holding the short-run terms fixed. It does not establish a causal intervention or a forecast gain. The Treasury residual diagnostic also prevents presenting the full two-equation specification as comprehensively validated.

For a fixed, prespecified spread, its unit-root assessment is different from testing residuals after estimating an arbitrary cointegrating slope. An estimated long-run relation needs the corresponding Engle–Granger or Johansen inference and appropriate deterministic/lag assumptions. [Statsmodels cointegration documentation](https://www.statsmodels.org/stable/generated/statsmodels.tsa.stattools.coint.html)

The current ERE does not implement this model. Simply sending the two series to v2 fails the frequency resolver, as confirmed by the local probe. Forcing generic aggregation would still fail to reproduce the assignment's monthly-mean definition. It needs a separate profile, not a changed label on the current selector.

## 11. Recommended research sequence

These recommendations refine the existing proposal; they are not authorization records or promised results.

### 11.1 Study A: does CPI add predictive information for unemployment?

Fix the target as next-observation **UNRATE level**, with errors in percentage points. Fix CPI as monthly percentage growth. Initially retain the pilot's specified transformations for other inputs, explicitly recording that this choice was informed by previously inspected data.

Compare four models on identical forecast dates:

| Model | Purpose |
|---|---|
| Persistence | Predict the latest observed UNRATE level |
| Own-history AR | Establish what unemployment's own history predicts |
| Matched reduced | Own lags plus training-selected nuisance-control blocks, without CPI |
| Matched full | Exactly the reduced model's lag count, controls and sample, plus the CPI lag block |

The primary comparison is full versus matched reduced. Do not let the full model remove CPI, because that would erase the intended incremental comparison. Selecting two completely independent procedures is a different question and can be a separate benchmark.

For a training response at month \(s\), features are dated \(s-1,\ldots,s-p\). To predict \(t+1\), use \(t,\ldots,t-p+1\), subject to the declared availability assumption. A level reconstruction is required if a separately defined candidate predicts changes instead.

The existing plan proposes January 2000–December 2014 for initial estimation, January 2015–December 2019 for development (60 forecasts), and January 2020–September 2025 for a frozen-protocol retrospective audit (69 forecasts). These periods have already been inspected; chronology does not turn them into an untouched acceptance set. Later prospective or reconstructed real-time evaluation is separate.

### 11.2 Study B: does the mortgage–Treasury spread improve forecasts?

Create a two-series monthly-mean profile using the preserved coursework raw data and provenance. Do not automatically import the CPI pilot's controls, which would alter the question and shorten the history.

Compare persistence, a mortgage-only differences model, a two-rate short-run differences model, and the **same two-rate model plus the lagged spread**. The last pair isolates the additional spread information. Recover mortgage-level forecasts by adding the predicted change to the latest level.

The proposal uses initial estimation through December 1999, development during 2000–2009 (120 monthly forecasts), and retrospective audit during January 2010–October 2026 (202 forecasts). Cointegration eligibility, forecast performance and the adequacy of the companion Treasury equation must be separate findings. A useful negative or inconclusive result is still research evidence.

### 11.3 Evidence both studies should produce

For each scheduled origin, save the training cutoff, available data, transformations, selected terms, forecast, observed target, errors and any failure reason. Missing or failed fits must remain visible. The proposed persistence fallback can support an operational all-origin score, with raw-model coverage and conditional scores reported separately.

Report RMSE, MAE, mean error, paired sample counts and predeclared time slices. Define relative RMSE improvement as:

\[
100\left(1-\frac{RMSE_{full}}{RMSE_{reduced}}\right).
\]

Keep coefficient uncertainty, uncertainty in comparative performance and future-observation prediction intervals separate. If using the plan's paired stationary bootstrap, resample all models' error columns together in dependent blocks. Its stability assumptions and sensitivity to block length must be stated; it does not remove prior researcher choices or structural breaks. [arch time-series bootstrap documentation](https://bashtage.github.io/arch/bootstrap/timeseries-bootstraps.html)

The plan's suggested thresholds—60 paired audit origins, 95% raw coverage, 5% RMSE gain and the associated MAE/uncertainty conditions—are **proposals**, not universal standards or agreed team gates. Freeze any adopted rules before evaluating the audit and retain unfavorable outcomes.

### 11.4 Implementation order and preservation

1. Freeze profile semantics, data provenance, partitions and decision rules. Preserve the current pilot as a regression baseline.
2. Build a chronological evaluator with meaningful leakage, lag-direction, unit and matched-sample checks. Complete Study A before claiming improved forecasting.
3. Add the distinct monthly-mean ECM profile and Study B. Reproduce its coursework conventions separately from any revised research specification.
4. Export immutable evaluated bundles with origin-level evidence and independently recalculated headline metrics.
5. Add a versioned evaluation contract and report lookup to the application, then update UI and synthesis wording to match the evidence.
6. Collect genuinely subsequent or reconstructed issue-time evidence before making real-time deployment-quality claims.

Rolling estimation and bootstrap analysis should run offline. The current request path should retrieve an evaluated report with exact profile matching. Extending the HTTP timeout is not a substitute for a research pipeline.

## 12. What changed recently, and what the team should review

Git history identifies Martin's November 22 commits `badf3e2` and `2c31777` as the on-demand fitting and application wiring changes. They predate the preserved pre-pull revision `1aeaaf6`.

Between that pre-pull revision and current `95c8ec3`:

| Change | Effect on ERE |
|---|---|
| `6e88794`, Martin, November 27 | Configurable acquisition/client/stage waits and supporting infrastructure settings |
| `3d73467`, Martin, November 27 | Clearer statistical-context presentation and broader frontend redesign |
| `features.py` and `selection.py` | No changes in this comparison |
| ERE contracts and request mapping | No changes in this comparison |

The new residual findings are therefore findings about the existing method, not evidence that the latest frontend redesign damaged the regression. Likewise, expanded on-demand semantic risks should be attributed to that feature's design, not to waiting-budget configuration.

Several older documents, including the preserved November 27 plan, refer to a fixed shared ten-second ERE budget. Ten seconds remains the default, but current code permits configuration up to 120 seconds. Historical evidence and the original plan were left intact; this report records the current distinction.

Suggested team review questions, in priority order:

1. Is ERE's immediate promise descriptive historical selection, evaluated predictive information, or both as separately named operations?
2. Which exact metric profiles are scientifically supported? In particular, should generic v2 pair results remain clearly separate from the claim's transformed quantities?
3. How should residual autocorrelation and period dependence affect interpretation and candidate development?
4. Which calendar/aggregation profiles are actually supported, and should annual coverage be explicitly marked unavailable under current data requirements?
5. Which paired forecast protocol and acceptance criteria should be frozen for Study A?
6. Should the two-rate ECM study proceed as a separate profile once the evaluator works?
7. What immutable provenance and numerical detail should the application expose for a research-quality report?

These questions do not reopen Harel's finished MS3 plan audit, record Martin's method acceptance, assign new owners, or imply team agreement. The [historical method decision](../ms3/ere-method-decision.md) and [current team map](../../team/README.md) remain the places for their respective records.

## 13. Verification receipt and source map

### 13.1 Fresh execution

All commands ran locally against the reviewed source with the existing component locks and isolated environments. No dependency files were changed.

| Check | Observed result |
|---|---|
| ERE feature, selection, history and runner tests | **43 passed**, verified command exit 0 |
| ERE service, live-service, artifact, service-edge and standalone-contract tests | **118 passed**, verified command exit 0; one test-client deprecation warning |
| Preserved-snapshot selection replay | Same selected lags/variables; full report exactly equal |
| Additional numerical audit | Residual diagnostics, period summaries, matched training comparisons and 384-model candidate search completed |
| Aggregation/resolver probes | Confirmed sum/last behavior, last-valid weekly stock behavior, unsupported mortgage pair and insufficient default annual window |
| Original Dynamic Modeling plan | SHA256 unchanged: `d32413ed390309822cc1f5254777e4b9876a2beab1433c08309f7cd2e6de8b87` |

These are 161 distinct tests, not 161 independent scientific validation experiments. Browser rendering, live FRED fitting, live cloud behavior and full end-to-end argument/Discussion execution were not rerun for this report.

The initial Windows log-capture commands surfaced `uv` installation notices on stderr as PowerShell errors even though pytest reported success. The two suites were rerun with quiet installation and explicit native exit propagation; those verified receipts above both exited 0.

From the repository root:

```powershell
uv run --quiet --link-mode copy --project ml --extra ere --locked --isolated python -m pytest -q tests/ml/test_ere_features.py tests/ml/test_ere_selection.py tests/ml/test_ere_history.py tests/ml/test_ere_runner.py

uv run --quiet --link-mode copy --project services/ere --extra live --locked --isolated python -m pytest -q tests/ere tests/ml/test_ere_artifacts.py tests/ml/test_ere_service_edges.py tests/contracts/test_ere_contracts.py

# Choose a new output directory: completed selection bundles are immutable.
uv run --quiet --link-mode copy --project ml --extra ere --locked --isolated python -m antagonist_ml.ere.runner select --config configs/ere_pilot.yaml --snapshot artifacts/ere/martin-pilot-2026-11-06/history --output artifacts/ere/dynamic-modeling-review-2026-11-29/replay-new

# Local supplementary audit script uses the review's existing replay/ directory.
uv run --quiet --link-mode copy --project ml --extra ere --locked --isolated python artifacts/ere/dynamic-modeling-review-2026-11-29/audit.py
```

Local evidence: [numerical audit JSON](../../../artifacts/ere/dynamic-modeling-review-2026-11-29/audit-results.json), [audit script](../../../artifacts/ere/dynamic-modeling-review-2026-11-29/audit.py), [modeling test log](../../../artifacts/ere/dynamic-modeling-review-2026-11-29/ml-tests-verified.txt), [service test log](../../../artifacts/ere/dynamic-modeling-review-2026-11-29/service-tests-verified.txt), [replayed report](../../../artifacts/ere/dynamic-modeling-review-2026-11-29/replay/report.json).

The original report SHA256 is `5757538a943fbee1b554a6aaa731d3f5ab4bbe0503bdcc1f8dd249d1cb1fc676`. Original snapshot ID: `1622076668a96b251c7782c8c587f5716eff96125ef3396cb898fe0eea2525d9`. The new replay run ID is `c743afce395f0093387ead1cfc7437b48f7f270e838780e3e80570c9ccd639c1`. Different run identities are compatible with identical model reports because the manifest includes software/source provenance beyond the numerical result. Hash agreement establishes identity, not scientific validity.

### 13.2 Repository sources

| Source | Why it matters |
|---|---|
| [README](../../../README.md), [documentation map](../../README.md), [current architecture](../../architecture/current-technical-architecture.md) | Entry points and implementation/planning distinctions |
| [Argument flow](../../architecture/argument-verification-flow.md), [routing handoff](../../team/ERE_ROUTING_HANDOFF.md) | Factual gates and relationship scope |
| [Martin's notebook](../../../experiments/martin/predictor_selection_design.ipynb) | Original method and authorship; no production import |
| [Pilot config](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/configs/ere_pilot.yaml) | Fixed seven-series profile and selection parameters |
| [Features](../../../ml/src/antagonist_ml/ere/features.py), [selection](../../../ml/src/antagonist_ml/ere/selection.py) | Calendar, transformations, lag/BIC and block-selection implementation |
| [History](../../../ml/src/antagonist_ml/ere/history.py), [runner](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/ml/src/antagonist_ml/ere/runner.py), [artifact loader](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/ml/src/antagonist_ml/ere/artifacts.py) | Acquisition, immutable provenance, replay and serving validation |
| [Live modeling](../../../ml/src/antagonist_ml/ere/live.py), [catalog](../../../ml/src/antagonist_ml/catalog.py) | Pair resolution, frequency, aggregation and pinned metadata |
| [ERE service guide](../../../services/ere/README.md), [frozen service](../../../services/ere/src/antagonist_ere/main.py), [live service](../../../services/ere/src/antagonist_ere/live.py) | Actual endpoints and service operation |
| [Mapping](../../../packages/contracts/src/antagonist_contracts/ere_mapping.py), [contracts](../../../packages/contracts/src/antagonist_contracts/ere.py) | Exact metric binding and compact application payload |
| [API client](../../../services/api/src/antagonist_api/ere_client.py), [adapter](../../../services/api/src/antagonist_api/orchestration/ere_adapter.py) | Optional enrichment, shared budgets and failure isolation |
| [Frontend ERE component](../../../apps/web/features/workspace/ERERelationshipEvidence.tsx) | What users actually read about the result |
| [Martin review handoff](../ms3/ERE_MARTIN_REVIEW.md), [stage 1 evidence](../ms3/evidence/ere-stage1-2026-11-06/README.md) | Dated method parity and original numerical evidence |
| [Vertex pipeline](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/services/ere/vertexpipeline/README.md), [cloud evidence](../ms3/evidence/cloud-deploy-2026-11-11/README.md) | Historical cloud execution and its limits |
| [Existing Dynamic Modeling plan](ERE_DYNAMIC_MODELING_PLAN.md) | Detailed proposed profiles, partitions, metrics, safeguards and integration sequence |

Coursework inspected for the concrete examples lives outside this repository under the shared `HARVARD FINAL/Dynamic Modeling` directory: `assignment8/Assignment08_GH.ipynb`, `assignment8/results/c_oos_summary.csv`, `assignment10/Assignment10_GH.ipynb`, `assignment10/results/summary.json`, and `assignment10/results/residual_diagnostics.csv`. Those are local saved educational artifacts, not published ERE evaluation bundles.

**Review conclusion:** the implementation is a reproducible and carefully bounded historical selection baseline. The most valuable next step is to establish exact economic profiles and measure incremental forecasting performance with appropriate dynamic diagnostics. The current evidence supports that research direction; it does not yet establish improved forecasting, a long-run equilibrium model, or causal explanation.
