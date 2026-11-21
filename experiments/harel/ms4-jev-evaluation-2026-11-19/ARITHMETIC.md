# Independent arithmetic extension

Experiment only, November 19, 2026. No production verifier was modified.

The earlier 12-case baseline left the CPI percentage change in the ERE example
unscored. `arithmetic_audit.py` closes that arithmetic coverage gap with a separate
implementation using exact `Fraction` values constructed from decimal strings.
It imports the existing **test** auditor for compare/value/cross checks and never
imports a production verifier or production arithmetic helper.

## Supported change checks

For starting observation `a` and ending observation `b`:

| Measure | Independently computed value |
|---|---|
| Relative percent | `100 * (b/a - 1)`; requires `a > 0` |
| Percentage points | `b - a`; catalog units must be `Percent` |
| Absolute | `(b - a) * catalog_unit_multiplier / claimed_scale` |
| Ambiguous percent or pp | Compute both; their predicates must agree |

An increase/decrease claim also requires `direction * change > 0`. Thresholds
are compared as exact rational numbers, before display rounding. `equal` is exact;
`about` uses the decimal precision written in the quantity to define a half-open
rounding interval. The displayed result retains the signed change and uses
six-decimal half-up rounding. Every candidate series must agree on the verdict.

The new change path covers exact level observations at monthly, quarterly,
annual, daily and weekly period formats. The annual observation day comes from
catalog metadata. Signed magnitude views negate the published values first.
Year-over-year transformed **change** checks and daily selector policies are
explicitly unsupported, raising `UnsupportedAudit`; they must be counted as
unscored. Existing compare/value/cross behavior is delegated without expansion.

Missing, duplicate or extra observations, null values, incompatible percentage
point units and nonpositive relative-percent baselines return an independent
`INSUFFICIENT_EVIDENCE`, not a successful numerical verification.

## Recorded receipt result

The preserved November 19 baseline returned CPIAUCSL observations of `255.802`
and `257.042` for May and June 2020. The independent result is:

```text
100 * (257.042 / 255.802 - 1) = 62000 / 127901
displayed: 0.484750 percent
0.484750... > 0.4: supported
```

That agrees with the saved application's `SUPPORTED` verdict and displayed
`0.48475`. This is a replay of returned observations, not a new FRED acquisition.

## Validation

From the repository root:

```powershell
python -m unittest discover -s experiments/harel/ms4-jev-evaluation-2026-11-19 -p test_arithmetic_audit.py -v
```

Executed November 19: **15 tests passed**. Coverage includes the recorded ERE
receipt; signed decreases; wrong direction; no change; strict equality;
half-open rounding boundaries; comparisons before display rounding; zero and
negative baselines; missing/extra/duplicate/null observations; percentage-point
unit mismatch; disagreement between readings; absolute unit conversion;
unsupported transforms; and legacy delegation.

## Limits and promotion decision

This validates the arithmetic of the **emitted** interpretation. It does not
prove that Jev selected the right series, period, unit, or natural-language
meaning; those require independent expectation checks. It does not authenticate
FRED observations or revalidate their full metadata/vintage provenance. The
legacy auditor retains its existing limitations. Fractional arithmetic is
independent execution, not independently reviewed human labels.

The evidence supports considering this extension for the maintained evaluation
tool after review. It supplies no evidence for changing production arithmetic.
Unsupported operations must remain visible as coverage gaps when promoted.
