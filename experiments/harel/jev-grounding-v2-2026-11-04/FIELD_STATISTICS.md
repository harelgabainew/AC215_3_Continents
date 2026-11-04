# Which fields fail? — analysis of the recorded final runs

Jev did not omit JSON fields. All **1,254 final broad-run responses** contained
all **38 requested typed answers**: **47,652/47,652 valid answers**. All **869
assembled native claims** validated against `ClaimSpec`. A valid typed answer
can still select `none`, choose a wrong interpretation, fall below our threshold,
or conflict with another answer when the adapter assembles the claim.

This is new offline analysis of saved responses. No API calls, model changes,
threshold changes, reference edits or production changes were made. The original
[experiment evidence](results/evidence.zip) remains unchanged. The
[field statistics and case-level evidence](results/field-statistics.json) retain
the counts, methods, source hashes and affected case IDs.

## Golden cases: agreement with each expected field

The denominator is the **163 supported claims** from the 174-case golden set.
The 11 outside-catalog claims require abstention and are excluded from extraction
accuracy. Only applicable fields enter each row. All reference series were in
the retrieved candidates for these 163 claims. Raw answers are examined even
when the adapter refused to emit a claim, avoiding a successful-output-only score.

“Match” below means agreement with the reference's expected representation. It
does not prove independent semantic accuracy: a year-over-year value can also be
expressed as a change or endpoint comparison. Field failures overlap.

| Meaning / actual model field | Matches | Rate | What did not match |
| --- | ---: | ---: | --- |
| Supported single-claim scope — `scope` | 163/163 | 100% | None |
| Operation form — `form` | 161/163 | 98.8% | Two alternative YOY representations |
| First metric's complete series set — `metric0` | 149/163 | 91.4% | 9 extra/different alternative sets; 5 `none` selections |
| Second metric — `metric1` | 17/19 | 89.5% | Two alternative-series set mismatches |
| Number of stated observation targets — `period_count` | 160/163 | 98.2% | Two YOY representation differences; one forecast horizon counted as another observation |
| First-mentioned date — `extract_p0_*` | 151/163 | 92.6% | Unresolved/misaligned source date |
| Second-mentioned date, when required — `extract_p1_*` | 87/91 | 95.6% | Four unresolved weekly dates |
| Resolved source dates — date components together | 149/163 | 91.4% | Nine weekly phrases; two “year to June” phrases; three extra-period cases |
| Comparison target / operand order — `comparison_target` | 87/87 | 100% | None in applicable comparisons |
| Higher/lower/same relation — `relation` | 87/87 | 100% | None |
| Increase/decrease for amount changes — `change_direction` | 25/25 | 100% | None |
| Starting period for a change — `change_baseline` | 25/25 | 100% | None; includes two implicit previous-month baselines |
| Explicit numeric amount, preserving decimal precision — `extract_quantity` | 65/66 | 98.5% | `-$37` was absent from the offered candidates |
| Numeric scale, where a number was extracted | 65/65 | 100% | The missing amount is excluded from this conditional row |
| Explicit unit type — `extract_unit_concept` | 66/66 | 100% | Includes correct `currency` selection for `-$37` |
| First metric's level vs YOY transform — `view0` transform component | 153/163 | 93.9% | Ten transform disagreements |
| First metric's signed balance vs deficit magnitude — `view0` magnitude component | 162/163 | 99.4% | One magnitude disagreement |
| Second metric's transform and magnitude — `view1` | 19/19 | 100% | None |
| Numeric comparator / tolerance — `amount_comparator` | 55/68 | 80.9% | 11 `about → equal`; two `above → more` representation differences |
| Implicit zero/one/double/half operation — `implicit_amount` | 9/10 | 90% | One alternative YOY representation |
| Compatible aggregation branch — `aggregation` | 129/163 | 79.1% | 34 selections incompatible with this adapter's expected branch |

The last row is **adapter-route compatibility**, not a claim that 34 mathematical
interpretations were inherently wrong. Our `year_over_year_endpoints` branch
accepts one stated monthly target. Jev sometimes selected it for an explicit
two-date comparison; those choices cannot pass the current branch's shape check.
Likewise, `above` and `more` can express the same threshold in different forms.
The stricter reference representation and our assembly rules matter.

The first-metric row includes the already documented CPI ambiguity where the
reference specifies CPIAUCSL but the model preserves CPIAUCSL and CPIAUCNS. The
reference remains unchanged. The table scores complete alternative sets, not
merely whether one correct series appears somewhere in the answer.

## Why the full golden result is much lower

Among 163 supported claims, the adapter emitted **87 claims**: **79 exact and
8 incorrect**. It rejected the other **76**. The 11 unsupported cases were all
correctly rejected, giving the previously reported **90/174** total.

| First stopping reason for the 76 missed supported claims | Cases |
| --- | ---: |
| A required selected answer was below our 0.65 threshold | 44 |
| Year-earlier branch received the wrong number/type of periods | 13 |
| Date extraction did not resolve | 11 |
| No matching first metric selected | 5 |
| Representation/observation-calendar constraint | 2 |
| Value/cross-series form had more than one common period | 1 |

These categories are disjoint first stopping reasons, not a complete count of
all problems per case. Confidence counts across individual fields overlap.
For example, 11 first-metric selections matched gold but were below the threshold;
eight combined `view0` selections likewise matched gold but were below threshold.
Selected-answer probability is not a calibrated probability of correctness.

The **eight incorrect emitted claims** have a much narrower failure pattern:

- Three added alternative series beyond the reference.
- Four changed rounded measurements into exact equality (`3.9%` became exactly
  3.9 rather than the reference's rounded/about interpretation).
- One changed “about `-$37`” into merely “below zero.” The raw comparator was
  correctly `about`, and the raw unit was correctly `currency`. Our number grammar
  omitted the negative-currency candidate; subsequent implicit-zero assembly lost
  the amount. This is an experiment-code failure as well as a failed final claim.

Conditional on the 87 emitted claims, dates and transformations match **87/87**,
series sets **84/87**, normalized numeric values **36/37**, numeric
comparators/tolerances **32/37**, comparison direction **50/50**, and change
direction/measure **7/7**. These conditional figures must not replace the
all-supported-claims table above.

## The 1,000-series template test has a different bottleneck

These are explicit-ID claims with two ISO dates, not 1,000 independent natural
arguments. Raw component agreement can therefore be checked directly against
the source date strings.

| Raw field | Matches | Correct selections below our 0.65 threshold |
| --- | ---: | ---: |
| Series ID — `metric0` | 995/1,000 | 0 |
| First date year — `extract_p0_year` | 1,000/1,000 | 0 |
| First date month — `extract_p0_month` | **891/1,000** | **130** |
| First date day — `extract_p0_day` | 1,000/1,000 | 7 |
| Second date year — `extract_p1_year` | 1,000/1,000 | 0 |
| Second date month — `extract_p1_month` | 1,000/1,000 | 9 |
| Second date day — `extract_p1_day` | 1,000/1,000 | 0 |
| Scope, form, period count, direction, target, level transform | 1,000/1,000 each | 0 |
| Aggregation route | 996/1,000 | 3 |
| Correct absence of a numeric amount | 1,000/1,000 | 0 |

All 109 first-month disagreements are **`none`**, not another calendar month;
104 refer to January. Another 130 first-month answers were correct but low enough
to block acceptance. Thus the first-month selection and its confidence gate are
the main catalog bottleneck. A low field shown here may not be reached if an
earlier check already rejects the claim; the columns are not additive to the
264 whole-claim abstentions. Five source templates are future-dated and properly
outside the historical task, independent of extraction accuracy.

On the 30 supported reserved synthetic cases, source dates matched **30/30** and
literal amounts **15/15**. Those phrases share development templates; this does
not override the failures on other date formats or establish general reliability.

## Fields that are not separate Jev extractions

The broad adapter constructs the native JSON from model choices and local policy.
Some top-level fields are compatibility defaults, so a null field is not always
a missing extraction.

| Native JSON field(s) | Origin / interpretation |
| --- | --- |
| `series_id` | First selected left-hand series; full alternatives are in `verification_check.left/right.series` |
| `metric`, `unit`, `geography` | Catalog title, native units and metadata for the selected series |
| `period_a`, `period_b` | Model date components plus code's calendar/frequency/operand mapping |
| `operator` | Model relation/comparator/direction, composed with target and implicit-operation rules |
| `aggregation` | Model-selected branch mapped to a code-defined label |
| `verification_check` | Nested calculation: kind, series, transforms, magnitude, periods, quantity, scale, measure and direction |
| `claimed_quantity`, `claimed_quantity_unit` | Legacy top-level fields default to null; broad amounts are in `verification_check.quantity`, `.scale` and `.measure` |
| `transformation` | Legacy top-level default; broad transforms are in `verification_check.left/right.transform` |
| `comparison_basis` | Adapter constant `point` |
| `claim_text` | Original input copied unchanged |
| `claim_id`, `parser_version` | Contract default and adapter version constant |
| `unresolved_fields` | Empty for accepted proposals; rejected proposals return no native claim |
| `resolved_periods`, `temporal_issue` | Contract defaults; experiment date diagnostics and reasons are stored separately |

Optional source-span boundaries and unused relative-date/offset questions do not
have independent human gold labels here. Their schema completeness and provenance
warnings are recorded, but no invented extraction-accuracy percentage is assigned.

## Reproduction

The new analysis scripts are [field_semantic_stats.py](field_semantic_stats.py),
[field_extraction_stats.py](field_extraction_stats.py) and
[field_catalog_stats.py](field_catalog_stats.py). They read saved final runs and
original references, never the API. The retained JSON also includes the independent
native-schema audit and emitted-predicate projections. Source/reference hashes and
per-case decisions make all reported counts traceable. Definitions and exclusions
are embedded in the JSON; neither error percentages nor overlapping field counts
should be summed to infer whole-claim accuracy.
