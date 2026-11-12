# MS3 ERE method decision

**Status: Open — forecasting/evaluation decision template; independent acceptance pending.**
Prepared November 4, 2026 from the [active plan](PLAN_ms3_v2.md#7-ere-research-resolve-methods-before-full-implementation).
Harel and Martin share the investigation; Pam checks training/serving constraints.
Record actual participants and decisions when the investigation occurs.

**November 6 implementation context:** Martin's monthly ADF/BIC predictor-selection
pilot has been reproduced, packaged and attached to eligible factual gates as
in-sample context. See [Martin's review handoff](ERE_MARTIN_REVIEW.md) and the
[integration record](evidence/ere-stage3-2026-11-06/README.md). It establishes an
implemented diagnostic, not a forecasting method, evaluated uncertainty or team
approval of the choices below. Preserve the blank decision fields until actual
decisions and participants are recorded; do not infer acceptance from a push.

The [November 11 cloud record](evidence/cloud-deploy-2026-11-11/README.md)
adds a succeeded Vertex snapshot/selection/validation run and deployed bundle.
This operational evidence does not resolve any blank forecasting/evaluation
decision below or change the pilot into a causal or held-out prediction result.

## Required question and outputs

The chosen method must serve the argument workflow: historical subclaims retain
exact checks, forecasting supplies evaluated uncertainty, a matched comparison tests
incremental predictive information, and explanation preserves those boundaries.
Predictive improvement does not identify a historical causal effect. Catalog-wide
eligibility is distinct from validated model/report coverage.

The plan's monthly one-period pilot, cohort size and model candidates are starting
proposals. No entry below selects them by default.

| Decision | Selected option / evidence (unfilled) |
|---|---|
| Empirical question and relation direction | |
| Target formula, transform and units | |
| Series/cohort and predictor groups; selection rationale | |
| Frequency, calendar, seasonal-adjustment policy and horizon | |
| Origin, issue time, data cutoff and label-availability policy | |
| Snapshot/revision policy and acquisition bounds | |
| Missingness, continuity, minimum-history and compatibility rules | |
| Per-series/cohort/global model strategy | |
| One candidate model family and exact target-space baseline(s) | |
| Feature groups/lags and full-versus-reduced comparison | |
| Train/calibration/validation/test windows and horizon-aware exclusions | |
| Interval method, calibration data and release criteria | |
| Primary metrics, selection/tie rule and fixed failure denominators | |
| Released artifact/report coverage and unsupported outcomes | |
| Runtime/dependency compatibility, latency and cost bounds | |
| Meaning of current-data or “real-time” acquisition for this scope | |

## Decision record

- **Decision date and participants:**
- **Evidence/pilot commands, code/data versions and results:**
- **Alternatives considered and reason for selection:**
- **Known limitations and unresolved disagreement:**
- **Numeric criteria frozen before final evaluation:**
- **Accepted scope, decision authority and follow-up owners:**
- **Resulting configuration/contract/plan references:**

Before full training, identify the exact cohort, transforms, splits and selection
rules. After training, link actual model/report identities and measured outcomes.
Do not fill this record from assumptions, inspect the holdout to choose favorable
criteria, or treat the existence of this file as completion of the research gate.
