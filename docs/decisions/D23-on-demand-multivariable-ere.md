# D23: on-demand ERE only, several explanatory series, lean output

Date: November 30, 2026. Authorized by Martin on the `ERE` branch. Teammate
review is not recorded; Harel (who built the frozen-report integration) and Pam
(who owns the ERE cloud stack) should confirm before this reaches `main`.

## Decisions

1. **On-demand ERE is the only ERE path.** The frozen-report service (v1), its
   offline snapshot/select runner, the `configs/ere_pilot.yaml` profile, the
   Vertex AI bundle pipeline and the `ere_request`/`ere_response` contract
   envelopes are removed. Every eligible relationship is fitted from fresh FRED
   data. The cloud ERE stack now deploys only the service, with the FRED secret.
2. **Several explanatory series.** For "A and B therefore C" (jointly asserted
   premises, every premise factually supported), the premise series enter one
   model together with the five monthly controls, and the existing ADF → lag-BIC →
   backward-BIC procedure runs unchanged. At most three distinct premise series;
   repeated series count once; a premise sharing the conclusion's series, or
   either/or premises, are refused. A control that is also a premise series enters
   as an explanatory series.
3. **Lean output.** A completed fit reports, per explanatory series, whether it is
   `relevant` (in the final model) and its `direction`; the final `equation`
   (structured terms and a readable line); the fitted `sample`; and the
   `data_vintage`. Direction is the sign of the long-run effect: the series' summed
   lag coefficients divided by (1 − the target's summed own-lag coefficients). No
   significance test is reported. ERE does not compare the direction with the
   argument's wording; it receives only series IDs.

See the [ERE service](../../services/ere/README.md) and the
[current argument flow](../architecture/argument-verification-flow.md).

## Consequences and required actions

- **Before merging to `main`:** remove the old pipeline bucket from the ERE stack
  state, or the automatic ERE deploy fails (see the
  [ERE stack guide](../../services/ere/pulumi/README.md#one-time-migration-from-the-pipeline-stack)).
  Deploy the API, ERE service and web app together: the `ere_live` record changed
  shape under contract 0.10.0.
- Stored analyses or Discussion jobs that contain an older ERE record (v1, or the
  earlier single-predictor on-demand shape) no longer validate when read.
- The frontend is already updated on the branch (generated types, runtime guard
  and the Statistical context panel); colleagues review rather than build it.
- The MS4 [dynamic-modeling proposal](../milestones/ms4/ERE_DYNAMIC_MODELING_PLAN.md)
  assumed the frozen snapshot loader and runner; they are recoverable from commit
  `e72a3be` if that plan proceeds.

## Verification and limits

Local offline suites passed on November 30: API lane 5,303, ERE service lane 97,
ERE fitting lane 40, frontend 138, plus lint, data integrity and the frontend
build. A local run against live FRED (target INDPRO,
explanatory PCE) completed with PCE relevant and a negative long-run effect.
Not verified: CI Docker image builds, a live Jev extraction of a multi-premise
sentence, and any cloud on-demand request (memory and timeout defaults are
unmeasured). The fit remains in-sample predictor selection, not a forecast
evaluation or causal finding.
