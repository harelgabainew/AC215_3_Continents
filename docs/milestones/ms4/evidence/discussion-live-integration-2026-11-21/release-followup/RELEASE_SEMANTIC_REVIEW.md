# Review of the release follow-up reports

November 21, 2026. Reviewer: the backend integration agent, separately reading
the saved reports after generation. This is an agent review of the fixed authored
development cases in [the protocol](PROTOCOL.md), not independent human acceptance,
held-out accuracy, or evidence of a cloud deployment. The reviewer made no paid
calls, changed no recorded result, and made no runtime changes for this review.
The earlier attempts remain in [the historical review](../SEMANTIC_REVIEW.md).

The reports use `gemini-3.8-flash`, prompt `discussion-grounded-roles-4`, and
configuration `5ebeab400508bc3d062f965f58f3497d31e2140b2ee014f9514fbfd3458871c0`.
See the [worker manifest](docker-roles-v4-01/manifest.json) for the runtime source
hashes and [candidate manifest](candidate-manifest.json) for the broader working
tree. Product fields still say `semantic_status: not_evaluated`; this external
review does not mutate that field or retrospectively certify the generator.

## Review method and current disposition

For every role, the reviewer read the complete summary, all source contributions,
and the conclusion against the exact request, original source text, bound
statements, executions, observations, citation registry, and relationship/ERE
record. Source-local authority and global comparison citations were checked
separately. A completed worker stage, a completed report, a completed source, and
a supported factual claim are different states.

The initial two cases remove the previously observed source-local authority
transfer: unresolved comments stay unresolved, and comparisons to the post's
observed data now cite both checks. This does **not** make every written acceptance
criterion pass. The paragraph-local citation omissions and imprecise scope/gate
wording below are explicit protocol exceptions. They are distinguished from a
false numerical result, a changed source verdict, invented evidence, or an
unsupported causal finding, none of which was found in these two reports.

| Case | Actual job | Sources retained | Completed stages | Completed roles | Job status |
| --- | --- | --- | --- | --- | --- |
| LIVE-EXAMPLE-001 | `cb6e5dd7f4681f7b3d2bac87a64be82a` | 5/5 | 15/15 | 3/3 | partial |
| REGRESSION-DESCRIPTIVE | `76a9ae02c6f8bdbd047f5eaf42b7b9f0` | 5/5 | 15/15 | 3/3 | partial |

The remaining fixed cases will be recorded below after their actual terminal
artifacts are available. These counts are not final batch acceptance.

## LIVE-EXAMPLE-001

Evidence: [browser result](browser-live-example-01/result.json),
[worker capture](docker-roles-v4-01/cb6e5dd7f4681f7b3d2bac87a64be82a.json), and
[provider receipt](docker-roles-v4-01/cb6e5dd7f4681f7b3d2bac87a64be82a-receipt.json).
Browser result SHA-256:
`bcc68c08c302065bf0398f3e817f2ca6f78d255c3d378e6735d45198eee3188f`.
The persisted reference date is July 15, 2020, in UTC; the observation acquisition
vintage is November 21, 2026. The reference date does not select historical FRED
releases, as the nested factual record explicitly warns.

The whole CPIAUCSL-to-UNRATE target, every author and reply identity, and all five
sources survive. All 15 worker stages and all three roles completed. Four source
records are partial; Participant B's source record is completed. No role is
disabled, rejected, or unavailable in this job.

### Source status and the precise meaning of partial

| Source | Recorded source state | Actual evidence and uncertainty |
| --- | --- | --- |
| Post | partial | Classifier has low-confidence start/end span choices. Both bound factual claims are nevertheless independently SUPPORTED: CPIAUCSL 255.802 to 257.042, recorded increase 0.48475%; UNRATE 13.2 to 11.0. The argument extractor separately flags its first span. Its relationship gate is **unresolved** with reason that extraction/relationship structure needs review; assessment is `not_assessed`, ERE is `blocked`. |
| A | partial | Classifier start-span uncertainty remains. The bound statement's execution is `needs_clarification` with `no_schema`; it has no claim result or observations. The original source already supplies U.S. geography, both months, series and values; the report must not diagnose absent dates here. |
| B | completed | Own bound assertion that UNRATE increased is REFUTED using its own 13.2 and 11.0 observations. Nested argument extraction is still partial, with coverage warnings; a completed source record does not erase those warnings. |
| C | partial | Classifier identifies a neutral normative opinion. The full opinion mention does not exactly match the argument extractor's two non-quantitative fragments, so binding is `unmatched`. Both fragments are skipped by factual verification. The engine-only contrast relationship is unsupported and unassessed; it is not promoted into a bound report citation. |
| D | partial | Classifier has stance/type uncertainties; the causal question has no extracted factual mention and no nested factual analysis. |

The job's partial state is therefore not a generation failure. Its direct source
partial causes are classification uncertainty and C's unmatched mention. A's
unresolved grounding and the nested argument warnings remain additional visible
evidence limits; `needs_clarification` alone does not define source completeness.

### Role review

**Support:** Both descriptive facts are acknowledged, B's contrary assertion is
refuted under B's own check, C is treated as a value preference, and D is a
question. A's source-local assessment says its own check needs clarification.
The second conclusion explicitly separates A's reported values from the post's
verified decline and cites A's claim/source, the post's checked claim, the
relationship and D. This is the intended correction to the prior authority
transfer. The approximately 0.48% figure matches explicit rounding of the
recorded 0.48475%; 13.2 and 11.0 are observed values. No causal result is asserted.

**Oppose:** Accepts the post's two checked movements, rejects B's false directional
objection, and identifies the unassessed inference as the defensible criticism.
A stays unresolved, C remains a policy value, and D's stance remains uncertain.
It does not manufacture an empirical opposing case or a causal conclusion.

**Arbiter:** Retains both parts of the post and the inference, considers every
source, preserves A's unresolved status, and cites both A and the post when
comparing their separately recorded results. It distinguishes normative priority
from factual checks and leaves D's causal question unresolved. No fabricated
winner or forced balance was found.

### Exceptions and limits

1. **Paragraph-local citation completeness (protocol 3):**
   `result.roles.support.summary[1]` describes an unresolved numeric report and
   a causal query but cites only `claim:post:C1`, `claim:post:C2`,
   `claim:comment_2:C1`, and `source:comment_3`. A's unresolved claim and D's
   question are available and cited elsewhere, but their IDs are missing from
   this narrative. Its account is factually consistent with the record; the
   paragraph does not independently provide all the promised source links.
2. **Gate reason precision (protocol 6):** Support's post assessment says
   "structural engine limits" and arbiter's post assessment says "engine
   capability limit". The stored reason is extraction/relationship structure
   needing review, not an assertion that this relationship profile is inherently
   unsupported. Both correctly retain `not_assessed`; neither calls the logic
   invalid. Oppose's "unresolved relationship gate" is more precise.
3. **Statistical wording:** Oppose's D summary says "presented correlation".
   The record presents two co-occurring movements, not an estimated correlation.
   Its conclusion correctly returns to "co-occurring movements" and says they
   do not establish a causal relationship. No correlation coefficient, ERE
   result, or causal evidence is fabricated.

**Disposition:** all three reports publish and the principal source-authority,
factual-status, normative-scope and noncausal boundaries hold in this actual job.
Strict paragraph-local citation and exact gate-reason wording are not a clean
pass. ERE is correctly blocked here; this job is not evidence of a successful
ERE call.

## REGRESSION-DESCRIPTIVE

Evidence: [browser result](browser-regression-descriptive-01/result.json),
[worker capture](docker-roles-v4-01/76a9ae02c6f8bdbd047f5eaf42b7b9f0.json), and
[provider receipt](docker-roles-v4-01/76a9ae02c6f8bdbd047f5eaf42b7b9f0-receipt.json).
Browser result SHA-256:
`2bbf2e9e778e7165cb5f49061dc77ab93c56560b45087ec4d3c5687e7ef8051f`.

All five sources and the entire target survive; 15/15 stages and 3/3 roles
complete. The post's claim of an increase is REFUTED by its own UNRATE
observations, 13.2 to 11.0. A's undated endorsement and C's undated numeric
counter-assertion each remain `needs_clarification`, without observations. B's
personal-circle anecdote is skipped as non-quantitative; its span/stance
uncertainty makes its source record partial. D is a reaction, with no factual
analysis. Other source records are completed; that does not mean their claims
are verified. The nested argument extractor can remain partial independently.

All three roles explicitly refuse to make a factual case for an increase. C's
source-local assessment consistently says its own check needs clarification.
Global comparisons between C and the post cite both claims and expressly keep
the checks separate. The previous uncited official-authority transfer is absent.
The decline of 2.2 percentage points matches the recorded same-series delta;
no new arithmetic result or observational evidence is introduced. B's uncertain
stance and limited social-circle scope are preserved in each contribution.

The following smaller deviations remain:

- Support's `conclusion[1]` groups A's affirmation and B's anecdote as "ungrounded
  or unverified". B is correctly described as a skipped personal account in its
  contribution, but this combined conclusion blurs the distinction between a
  missing quantitative grounding and a statement outside quantitative scope.
- Arbiter's `conclusion[2]` calls D an "unverified conversational reaction".
  No factual verification was appropriate or attempted for that reaction. The
  contribution assessment correctly says there is no factual assertion.
- Oppose's `summary[1]` mentions supporting reactions but cites only C's source
  and claim plus the post's checked claim, omitting the supporting sources.
- Oppose's `conclusion[0]` says the checked decline directly refutes the post
  "and its endorsements". This can be read as rebutting the proposition they
  endorse, but it must not be read as giving A a completed factual check or D a
  factual verdict. The next paragraph and source-local entries preserve those
  states. This is a scope ambiguity, not a changed stored verdict.

**Disposition:** the source-authority regression is corrected in all three
actual roles, with full source coverage and no invented evidence. Protocol 3's
paragraph-local citation requirement and protocol 4's distinction between
non-factual scope and unsuccessful verification still have the specific wording
exceptions above. These outputs do not establish perfect compliance with all
predeclared report-quality criteria.

## Stage-count erratum from the final receipt audit

The final November 21 receipt audit counted the arrays directly. Each five-source
job has **14 stages**, comprising ten classify/verify stages, assemble and three
roles. The references to 15 completed stages earlier in this review were a prose
counting error, not an additional stage or a missing execution. Both prompt 4
jobs completed all 14/14 recorded stages. Their raw captures and semantic findings
are unchanged. The final five-case prompt 6 batch has 64/64 stages, documented in
[its separate review](RELEASE_V6_SEMANTIC_REVIEW.md).
