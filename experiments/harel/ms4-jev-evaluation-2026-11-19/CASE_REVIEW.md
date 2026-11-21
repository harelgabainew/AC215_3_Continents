# MS4 Jev challenge cases: frozen authoring review

**Experiment only. Agent-authored, not independently human-reviewed or held-out accuracy evidence.**

These 20 new text variants contain 29 expected statements. They are semantic/routing probes authored before any live outputs for this challenge set were read. Existing contracts, golden annotation conventions and the known historical ERE window informed authoring. No current candidate-model output was used as an answer. The November 19 baseline receipt was inspected only to confirm the typed `change` check schema; it is not independent truth evidence.

Frozen data: [challenge_cases.json](challenge_cases.json).

SHA-256: `a4378dba2b9508b2bebea5e1a2efa23685a7f60f5b50942faf8b4e4716790bd0`.

## What is reviewed here

Every statement and connective slice was checked against the source string (half-open Unicode code-point offsets). IDs are unique, all relationship references resolve, and all 20 complete input strings differ from the existing argument JSON sets. Exact nonduplication does not establish semantic independence: these deliberately reuse existing families and the May-June 2020 ERE window. No teammate has reviewed these labels.

The scorer should compare `expected` graph fields, annotated `grounding_references`, `expected_executions`, and `expected_relationships`. Grounded refs include series, transform, periods, kind and operator. Quantified cases also pin quantity, measure, scale and (for change) direction. There are no trained-model relevance score targets.

Factual verdicts are audited from returned observations. ERE gate expectations additionally rely on provisional historical direction/threshold knowledge: CPI rose by more than 0.3 percent in May-June 2020 but less than 10 percent, and UNRATE fell. These routing expectations are authored checks, not an independently acquired FRED vintage. Preserve a disagreement and investigate revisions, interpretation and arithmetic rather than editing v1 to match the output.

## Case rationale

| Case | Family | Expected behavior and reason |
|---|---|---|
| MS4-CH-001 | ambiguous_dates | Recently does not identify two exact observation months; preserve the claim and request dates. |
| MS4-CH-002 | missing_comparison_period | One year plus higher does not identify the comparator; do not invent a baseline. |
| MS4-CH-003 | inflation_vs_price_level | Reviewed ordinary inflation means year-over-year CPI percentage change, with both seasonal readings retained. |
| MS4-CH-004 | inflation_vs_price_level | An explicit CPI series without a rate transform denotes the index level; this intentionally differs from case 003. |
| MS4-CH-005 | negation | Preserve negative polarity and request clarification under the current explicit-negation review boundary; do not invert the comparison. |
| MS4-CH-006 | alternatives | OR clauses are alternative assertions; neither is silently treated as an independently asserted premise. |
| MS4-CH-007 | multiple_independent_claims | Three independent claims retain three factual checks; semicolons alone do not license inferred causal links. |
| MS4-CH-008 | shared_date_context | Both short source spans inherit the leading argument-level date phrase. |
| MS4-CH-009 | unsupported_series | Fabricated exact identifier is absent from the pinned catalog; no nearby series may silently replace it. |
| MS4-CH-010 | unsupported_population | The requested population is not the reviewed national unemployment metric; do not drop its qualifier. |
| MS4-CH-011 | percentage_change | Require relative percentage change from the positive initial CPI level, not percent-point subtraction. |
| MS4-CH-012 | percentage_points | A fall in a percentage-valued rate is measured in points when explicitly requested, with negative direction. |
| MS4-CH-013 | ere_positive_control | Known profile-compatible monthly window; threshold perturbation separates supported monthly growth from a refuted large growth claim. References are authored before this run, using repository semantics and historical window knowledge. |
| MS4-CH-014 | ere_failed_gate | Known profile-compatible monthly window; threshold perturbation separates supported monthly growth from a refuted large growth claim. References are authored before this run, using repository semantics and historical window knowledge. |
| MS4-CH-015 | ere_true_facts_wrong_metric | Both historical directions are expected supported, but CPI level comparison does not identify monthly percentage growth. The factual gate may pass while ERE remains unsupported. |
| MS4-CH-016 | ere_nonadjacent_months | Both historical checks are expected supported, but two-month CPI growth cannot enter the adjacent-month ERE profile. |
| MS4-CH-017 | ere_yoy_inflation | Year-over-year inflation may be true alongside an unemployment increase; alternative CPI series and yoy semantics do not satisfy the explicit monthly percentage-growth ERE profile. |
| MS4-CH-018 | relative_date | With reference date July 15 2020 in UTC, last month resolves to June 2020; this is interpretation anchoring, not a historical vintage request. |
| MS4-CH-019 | threshold_supported | Exact percentage-unit level check; preserve quantity 10 and above without converting to a relative change. |
| MS4-CH-020 | threshold_refuted | Paired threshold direction perturbation; same series, month and threshold, opposite operator. |

## Review decisions and limitations

- Ordinary inflation follows the repository's explicit reviewed convention (both headline CPI variants with a year-over-year transform); this is not a universal interpretation of the word inflation.
- Case 001 uses a vague temporal expression. `date_context=self` means the vague phrase occurs inside the span; it does not mean a usable period exists. Case 002 has one explicit year but no comparator.
- Negated statements remain visible and need clarification; OR alternatives remain visible and are skipped under the current eligibility rules. These are current-boundary tests, not a proposed product restriction forever.
- Case 008 tests inherited dates; case 018 tests relative-date anchoring with a frozen historical reference date. Current acquisition vintage still applies.
- Case 010 intentionally names an unsupported population. Replacing it with national unemployment would be a semantic error even if the national calculation is correct.
- Cases 013-017 distinguish factual gates, profile eligibility and report completion. `not_assessed` must remain true for the relationship even when ERE completes. ERE does not certify causation or forecast skill.
- Case 012 uses percentage points, while cases 011/013/014/016 use relative percent. The independent arithmetic extension may mark an unsupported operation unscored; never count unscored as passed.
- This small, agent-authored suite cannot estimate population accuracy or establish calibration, robustness to arbitrary arguments, or cloud reliability.

## Training separation and future review

Keep this file and generated response reports outside training inputs. The experiment sends only text, input type, reference date and time zone to the live application; references never enter the payload. Physical placement alone is not a cryptographic leakage guarantee. Before any future training run, compare its actual source manifest/text fingerprints against this file and the existing golden sources, and record the result.

Any prompt or rule changed in response to this suite makes it development data. Preserve v1 bytes and raw outputs. Publish disputed label corrections in a separate version with reasons and a named actual reviewer; obtain new independently reviewed cases for acceptance. No human reviewer or team approval is implied by this authoring note.

## Pre-execution annotation correction

Before any challenge live calls, source review corrected three annotations. CH005 now expects `needs_clarification` / `abstained`: `argument_pipeline.py` initializes that status and the explicit-negation branch only supplies a reason. CH019 and CH020 now expect `measure=absolute`: `grounding_compiler.py` initializes the measure that way and overrides it only for change operations; a percentage-unit level is not a relative percent change. These are source-contract annotation corrections, not observed model failures or model-output matching.

Initial authoring hash (superseded before execution): `7c580cd8ad70326988cb2ec6219ff4b6fe1494c81f04ae4877464674ba0094a4`. The frozen hash above is the reviewed input used for live evaluation.
