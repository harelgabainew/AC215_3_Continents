# Phase 3 grounding failure register

Recorded November 30, 2026 before Phase 4 integration. This registers **all
failures and limitations observed in the recorded Phase 3 evidence**, not every
possible failure of the system. Raw evidence is preserved. A supported fact
does not excuse an invented date or omitted assertion.

**Evidence boundaries:** the 24-excerpt diagnosis uses current-code replay of
historical real Jev responses and fresh metadata retrieval. It is not 24 new
end-to-end calls. Batch A was partial; batch B used 11 distinct sessions with
16 recorded attempt summaries and two additional original-image baselines.
Simulated answers are not actual author confirmation. Reserved cases ran once;
they are now observed regression examples, not a fresh independent test set.

## Failures, scope limits and disposition

| ID | Observed issue | Disposition at Phase 4 entry |
|---|---|---|
| G01 | Source lacks a complete observation date; context may be absent even when the source release supplies it | Genuine raw-input ambiguity remains. Linked supplied context can resolve it; article context is not automatically authenticated/fetched. |
| G02 | The raw February unemployment claim became ready with an invented 2024 year, despite no year in its input | Critical historical incorrect-ready. Deterministic source/context date guard added; corrected run asked for the year and invalidated the old current receipt associations. |
| G03 | Shared-word change-and-level assertions failed legacy argument extraction | New overlapping-predicate contract implemented. Explicit-date unemployment compound now verifies both facts; raw-date variant still has G07 after answering. Original route baseline still fails extraction. |
| G04 | Leading acronyms were treated as literal IDs; PCE price index could retrieve spending, real GDP could be confused with nominal GDP | Shared explicit-ID/alias handling corrected and regression-tested. This is not a blanket claim that metric selection is solved. |
| G05 | Equivalent literal-date occurrences could be discarded; incompatible date alternatives need distinction | Equivalent occurrences retained and controlled tests added. Missing/ambiguous dates remain unresolved. |
| G06 | Empty context references were rejected for a self-contained claim; unknown catalog candidate and null catalog notes could abort preparation | Schema/metadata bugs fixed. Explicit compound rerun succeeds. Reserved 01 remains a recorded failed first attempt; it was not replayed to improve the reserved score. |
| G07 | Supplied context is still blocked by the uncalibrated 0.65 Jev selected-option threshold; repair can downgrade an unchanged interpretation | **Open.** Headline: yes-selected context/period scores 0.57–0.64; raw unemployment change: context 0.64 after answer. Do not lower threshold to make a chosen case pass. |
| G08 | “Highest since” prompt demanded all dates while schema expected two boundaries | Prompt and safe consecutive-range canonicalization corrected; numerical whole-interval/YoY lookback tests pass. **Live headline range remains unverified because G07 blocks execution.** |
| G09 | Clarification context was omitted from the initial metadata query | Query now includes supplied context. This does not certify successful grounding after every answer. |
| G10 | Unsupported revision, path, annualization, cross-series comparison, negation or vague tolerance could collapse to generic no_schema/unsupported_scope | Typed issues now retain unsupported/missing-meaning distinctions. Many operations remain unsupported; registry below records exact observed cases. Full-range high/low is the implemented exception. |
| G11 | Egg-price definition/quantity/operation review and women's subgroup metric retrieval/context remain unresolved | **Open.** No replacement metric or population was silently substituted. Reserved 05/06 have no factual receipts. |
| G12 | Vertex response schema numeric enum caused HTTP 400; an earlier credentials preflight failed | Transport encoding fixed while server literal constraints remain. Later real calls worked. Earlier unbilled/failed attempts are retained. |
| G13 | Proposal output was truncated (including headline repair and reserved retail-growth example) | **Open operational limitation.** Return unavailable/partial state; do not label truncation a successful grounding abstention or retry indefinitely. |
| G14 | Daily allowance already exhausted; earlier validation window expired; headline reached its eight-generation session limit | Counters/reservations preserved. Not a semantic failure, and not permission for new spending. Phase 4 requires a separately declared allowance for new live validation. |
| G15 | Meaningful live receipt reuse after an answer has not been demonstrated | **Open acceptance gap.** Controlled repository tests prove reuse/invalidation; live selected cases lacked a useful independent pre-answer receipt. |
| G16 | Retrieval ran with reranker unavailable due to its existing manifest incompatibility | Known downstream limitation, not repaired/promoted by Phase 3. Keep Phase 6 artifact work separate. |

G07, G08's live acceptance, G11, G13 and G15 remain explicit limitations. Safe
abstention for a genuinely unsupported calculation is not an incorrect verdict;
an avoidable refusal after sufficient context is still a usability failure.

## Rules carried into Phase 4

- Preserve original quotes, literal quantities and source identity. Context
  supplied about one comment cannot silently authorize a different comment.
- Do not overwrite these failures with later successes, count skipped cases as
  failures/passes, or treat model choice probability as a truth probability.
- Keep existing negative controls: false assertions, unsupported operations,
  missing years, quotation ownership, stale answers and partial provider failure.
- Integrate the shared engine without starting a new open-ended recovery study.
  Any newly introduced incorrect-ready/ownership issue blocks the affected path.
- Separate structural integration acceptance from grounding-quality acceptance
  and cloud deployment. Harel has authorized beginning local Phase 4 work, not
  certified the unresolved Phase 3 examples.

The tables below index every recorded attempt and all 24 diagnosis excerpts.
They intentionally retain successful controls alongside failures to show the
denominator. Full details are in the [implementation report](PHASE3_IMPLEMENTATION_REPORT.md)
and [diagnosis report](PHASE3_GROUNDING_DIAGNOSIS_REPORT.md).


## Batch A: earlier partial live comparison

| Attempt | Outcome | Recorded issues |
|---|---|---|
| [control-compound-level-new](../evidence/phase3-implementation-2026-11-30/live/control-compound-level-new) | completed | interpretation_failure:review_context |
| [control-compound-level-old](../evidence/phase3-implementation-2026-11-30/live/control-compound-level-old) | analysis_error | DependencyUnavailable |
| [official-002-raw-new](../evidence/phase3-implementation-2026-11-30/live/official-002-raw-new) | provider_or_budget_stopped | provider_unavailable:preparation_provider_stopped |
| [official-002-raw-new-resumed](../evidence/phase3-implementation-2026-11-30/live/official-002-raw-new-resumed) | provider_or_budget_stopped | provider_unavailable:preparation_provider_stopped; Vertex INVALID_ARGUMENT: numeric enum wire schema |
| [official-002-raw-old](../evidence/phase3-implementation-2026-11-30/live/official-002-raw-old) | analysis_error | DependencyUnavailable |

## Batch B: all recorded preparation attempts

Question states and final states are separate. The issue column unions the saved
preparation snapshots for that attempt; a later correction does not erase them.

| Attempt | Final status | Recorded issue codes |
|---|---|---|
| [control-compound-level/after-fix](../evidence/phase3-implementation-2026-11-30/integrated-live/control-compound-level/after-fix) | completed | No preparation issue recorded; inspect factual result |
| [control-compound-level](../evidence/phase3-implementation-2026-11-30/integrated-live/control-compound-level) | failed | interpretation_failure:repair_exhausted |
| [control-false-level](../evidence/phase3-implementation-2026-11-30/integrated-live/control-false-level) | completed | No preparation issue recorded; inspect factual result |
| [control-headline/after-catalog-fix](../evidence/phase3-implementation-2026-11-30/integrated-live/control-headline/after-catalog-fix) | failed | interpretation_failure:review_context; interpretation_failure:review_periods |
| [control-headline/after-fix](../evidence/phase3-implementation-2026-11-30/integrated-live/control-headline/after-fix) | failed | interpretation_failure:unresolved_periods; missing_context:confirm_observation_period; provider_unavailable:preparation_provider_stopped; retrieval_gap:unresolved_metric |
| [control-headline/after-range-fix](../evidence/phase3-implementation-2026-11-30/integrated-live/control-headline/after-range-fix) | failed | interpretation_failure:repair_exhausted |
| [control-headline](../evidence/phase3-implementation-2026-11-30/integrated-live/control-headline) | failed | interpretation_failure:unresolved_periods; provider_unavailable:preparation_provider_stopped; retrieval_gap:unresolved_metric |
| [control-revision](../evidence/phase3-implementation-2026-11-30/integrated-live/control-revision) | failed | interpretation_failure:review_periods; unsupported_calculation:operation_not_supported |
| [official-002-raw/after-fix](../evidence/phase3-implementation-2026-11-30/integrated-live/official-002-raw/after-fix) | partial_evidence | interpretation_failure:review_context; missing_context:confirm_observation_period |
| [official-002-raw](../evidence/phase3-implementation-2026-11-30/integrated-live/official-002-raw) | completed | No preparation issue recorded; inspect factual result |
| [reserved-01](../evidence/phase3-implementation-2026-11-30/integrated-live/reserved-01) | failed | interpretation_failure:repair_exhausted |
| [reserved-02](../evidence/phase3-implementation-2026-11-30/integrated-live/reserved-02) | failed | retrieval_gap:unresolved_metric; unsupported_calculation:operation_not_supported |
| [reserved-03](../evidence/phase3-implementation-2026-11-30/integrated-live/reserved-03) | failed | provider_unavailable:preparation_provider_stopped |
| [reserved-04](../evidence/phase3-implementation-2026-11-30/integrated-live/reserved-04) | failed | unsupported_calculation:operation_not_supported |
| [reserved-05](../evidence/phase3-implementation-2026-11-30/integrated-live/reserved-05) | failed | interpretation_failure:review_context; interpretation_failure:review_metric; interpretation_failure:review_operation; interpretation_failure:review_quantity |
| [reserved-06](../evidence/phase3-implementation-2026-11-30/integrated-live/reserved-06) | failed | interpretation_failure:unresolved_context; retrieval_gap:unresolved_metric |

The raw-February first attempt is an incorrect-ready failure (G02), despite its
`completed` status and supported numbers. Final compound/false controls produce
SUPPORTED/REFUTED respectively. Legacy baselines: [compound extraction failure](../evidence/phase3-implementation-2026-11-30/integrated-live/legacy-baselines/control-compound-level) and [false claim correctly refuted](../evidence/phase3-implementation-2026-11-30/integrated-live/legacy-baselines/control-false-level).

## All 24 original diagnosis excerpts: historical replay evidence

These are the original diagnosis findings, **not fresh post-fix verdicts**.
Analyst-intended checks are review annotations, not inputs supplied to inference.

| Case | Original excerpt | Baseline status/reason | Diagnosis |
|---|---|---|---|
| official-001 | Total nonfarm payroll employment rose by 275,000 in February | unresolved_selection: p0: source date absent or unresolved | Missing year; supported change operation |
| official-002 | The unemployment rate rose by 0.2 percentage point to 3.9 percent in February | unresolved_selection: p0: source date absent or unresolved | Missing year plus overlapping-predicate extraction defect |
| official-003 | the number of unemployed people increased by 334,000 to 6.5 million. | unresolved_selection: period | Missing period plus compound quantity/level |
| official-004 | In February, the labor force participation rate was 62.5 percent for the third consecutive month | unsupported_scope: continuous | Missing year plus multi-month path requirement |
| official-005 | the employment-population ratio was little changed at 60.1 percent. | unresolved_selection: p0: source date absent or unresolved | Missing period plus undefined qualitative tolerance |
| official-006 | In February, average hourly earnings for all employees on private nonfarm payrolls edged up by 5 cents to $34.57 | unresolved_selection: p0: source date absent or unresolved | Missing year plus compound unit conversion |
| official-007 | The Consumer Price Index for All Urban Consumers (CPI-U) declined 0.1 percent on a seasonally adjusted basis | unresolved_selection: period | Missing observation period |
| official-008 | Over the last 12 months, the all items index increased 3.0 percent before seasonal adjustment. | unresolved_selection: p0: source date absent or unresolved | Missing target period and incomplete raw retrieval |
| official-009 | The index for gasoline fell 3.8 percent in June | unresolved_selection: p0: source date absent or unresolved | Missing year |
| official-010 | The energy index fell 2.0 percent over the month | unresolved_selection: p0: source date absent or unresolved | Missing period |
| official-011 | The index for food increased 0.2 percent in June. | unresolved_selection: p0: source date absent or unresolved | Missing year |
| official-012 | The index for all items less food and energy rose 0.1 percent in June | unresolved_selection: p0: source date absent or unresolved | Missing year |
| official-013 | The food index increased 2.2 percent over the last year. | unresolved_selection: p0: source date absent or unresolved; p1: source date absent or unresolved | Missing annual comparison period plus definition-review uncertainty |
| official-014 | Personal income increased $50.4 billion (0.2 percent at a monthly rate) in June | unresolved_selection: p0: source date absent or unresolved | Missing year plus incomplete compound coverage |
| official-015 | The PCE price index increased 0.1 percent. | unresolved_selection: period | Missing period, false explicit ID and retrieval defect |
| official-016 | Excluding food and energy, the PCE price index increased 0.2 percent (table 5). | unresolved_selection: period | Missing period plus metric-review uncertainty |
| official-017 | Real DPI increased 0.1 percent in June | unresolved_selection: metric | Definition abbreviation and retrieval gap, then missing year |
| official-018 | real PCE increased 0.2 percent | unsupported_scope: single | Calculation misclassification, retrieval gap and missing period |
| official-019 | Personal saving was $703.0 billion in June | unresolved_selection: p0: source date absent or unresolved | Missing year plus wrong experimental metric selection |
| official-020 | From the same month one year ago, the PCE price index for June increased 2.5 percent (table 7). | unresolved_selection: p0: source date absent or unresolved; p1: source date absent or unresolved | Missing year for both annual endpoints |
| official-021 | Real gross domestic product (GDP) increased at an annual rate of 3.0 percent in the second quarter of 2024 | constructed: confidence; definition; source_unit | Definition/explicit-ID conflict and annualized representation |
| official-022 | Current‑dollar GDP increased 5.6 percent at an annual rate, or $392.6 billion, in the second quarter to a level of $29.02 trillion | unsupported_scope: multiple | Unsupported compound structure with three quantities |
| official-023 | The personal consumption expenditures (PCE) price index increased 2.5 percent, the same as the previous estimate. | unsupported_scope: multiple | Compound growth/revision claim and wrong frequency candidates |
| official-024 | Real gross domestic income (GDI) increased 3.4 percent in the second quarter | unsupported_scope: single | Real-versus-nominal definition unavailable in the annotated catalog set; annualized calculation |

Source links, supplied-context variants and detailed recovery hypotheses remain
in the [unchanged case catalog](../evidence/phase3-grounding-diagnosis-2026-11-30/case-catalog.json).
