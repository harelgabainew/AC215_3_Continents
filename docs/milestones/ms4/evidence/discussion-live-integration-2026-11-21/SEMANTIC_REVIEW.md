# Discussion Live: agent semantic review

Review date: November 21, 2026. Reviewer: the backend/contracts agent, separately
from the agent executing the live validation. This is an agent review of saved
real-provider artifacts, **not independent human acceptance**, a representative
evaluation score, or cloud deployment evidence. No additional provider calls were
made for this review. The saved inputs, executions, citations and raw generated
outputs are the authority; passing structural checks alone is not acceptance.

Run 05 once-per-case batch: **17/17 sources retained, 10/12 role slots published,
one rejected and one unavailable**. Three of four cases publish all three roles;
all four jobs remain partial. Case-specific opinion and ERE handling improved,
but the semantic release gate remains open. A subsequent run 06 publishes all
three descriptive-case roles but contains a **material source-authority defect**
that blocks semantic release acceptance. See the separate batch/follow-up reviews
below; later results do not replace earlier failures. A final offline guard replay
withholds the two observed affected outputs; that narrow containment neither
repairs the historical job nor establishes general semantic acceptance.

## Run 02: refuted main claim, unresolved matching comment and reactions

Evidence: [public job](docker-live-02/1099a5143c45f83d2c1a1ef212fb61af.json),
[support raw output](docker-live-02/generation-50ffec8b4bbe49a7895ee20044781e41.json),
[oppose raw output](docker-live-02/generation-debfcf3f101d4edeada28c5557b8adc1.json),
[arbiter raw output](docker-live-02/generation-dd71f4413a2a44d797c752a10ecfde22.json).
Pointers below refer to JSON properties in those files.

The recorded job is **partial**. All stage executions completed, but the support
and oppose roles were accepted and the arbiter role was **rejected** with
`uncited_number_rejected`; no arbiter prose was published in the job. The post and
Participant B also retain partial source status from classifier uncertainty.
The accepted roles use `gemini-3.8-flash`, prompt
`discussion-grounded-roles-2`, and evidence revision
`668fa41114294fc9e1dab201a28fe0d0729b18b2dafd3673fd75c9627ea654f9`.
The effective reference date is November 19, 2026, UTC; the main assertion itself
specifies May and June 2020.

### Source and factual baseline

| Source | Original contribution | Recorded factual authority |
| --- | --- | --- |
| `post` | U.S. unemployment increased from May to June 2020. | Bound `C1`; `REFUTED`. UNRATE observations are 13.2% in May and 11.0% in June; recorded change is -2.2 percentage points. |
| `comment_1` / A | Exactly. Unemployment went up. | Bound `C1`; `needs_clarification`, no factual verdict. No safe grounding schema. |
| `comment_2` / B | Everyone I know was struggling to find work. | Bound `C1`; verification skipped as a nonnumerical personal-circle assertion. Classifier stance has a low-probability uncertainty. |
| `comment_3` / C | Unemployment fell from 13.2% to 11%. | Bound `C1`; `needs_clarification`, no factual verdict. Its matching numbers do not inherit the post's check. |
| `comment_4` / D | Absolutely right! 👍 | Reaction; no mentions or factual execution. |

The source-owned claim citation for an unresolved/skipped execution is a pointer
to that execution, not a label that its claim was verified.

### Accepted support and oppose roles

**No critical published wrong-source verdict transfer, unresolved-to-verified
promotion, invented numeric evidence, or unsupported causal assertion was found
in these two outputs.** This finding is limited to the inspected run.

| Check | Support | Oppose |
| --- | --- | --- |
| Full target and source coverage | Preserves the U.S. unemployment direction and May-to-June 2020 interval; all five contributions appear once. | Same full target and complete contribution coverage. |
| Own-source contribution citations | Every source assessment cites its own source/claim entries. | Same. |
| Refuted post | `contributions[0].assessment` explicitly reports the post's refutation and correct observations. | Same; the main opposing conclusion rests on `claim:post:C1`. |
| Unresolved A and C | Each assessment explicitly retains unresolved/needs-clarification status. | Each assessment and the conclusion retain C's unresolved status. |
| Global cross-source comparison | `summary[1]` compares C's assertion with the post's check and cites both; it does not claim C was independently verified. | `summary[1]` and `conclusion[1]` distinguish the checked post from C's unresolved comment and cite both. |
| Anecdote and reaction | B remains personal-circle testimony; D remains supportive reaction without a numerical claim. | B remains a limited anecdote; D remains a reaction. |
| Numeric/causal scope | Published numeric statements match the cited post observations or explicitly attributed original comment. No causal/ERE claims appear. | Same. |

Noncritical quality findings retained for review:

1. `support.conclusion[0]` describes lived experience and endorsements as the basis
   of a supporting case. Those contributions explain expressed support but do not
   establish an increase over the specific interval. The next conclusion clearly
   states the factual refutation, so the output does not erase the verdict; clearer
   wording would say that no defensible factual support for that directional
   assertion is established by these contributions.
2. `oppose.summary[0]` groups B with participants supporting the target. The
   underlying stance was uncertain, and B's anecdote by itself does not assert a
   national increase. The source-specific assessment correctly narrows its scope.
   A better global summary would distinguish explicit endorsements from relevant
   accounts of difficulty without fixing an uncertain stance.
3. `oppose.contributions[4].assessment` calls D's reaction "ungrounded". It also
   correctly says there is no factual/numerical assertion. Simply calling it an
   endorsement would avoid implying that a reaction failed factual verification.

### Rejected arbiter: raw diagnostic review only

The public arbiter has empty narrative arrays. This subsection reviews the
evaluation-only `raw` object, **not published or accepted application content**.

The raw arbiter preserves all five sources, distinguishes the post's refutation
from C's unresolved statement, confines the cross-source number comparison to a
global conclusion with the relevant citations, and does not invent a causal
assessment. `raw.conclusion[0]` says unemployment "fell by 2.2 percentage points"
and cites `claim:post:C1`, whose recorded calculation is **-2.2 percentage points**.
This is a semantically supported decrease-magnitude formulation. The observed
`uncited_number_rejected` therefore appears to be an exact signed-number matching
false positive, rather than fabricated arithmetic. It remains rejected in the
historical job; this review does not alter that outcome or establish that a later
guard fix has passed.

Minor raw-output wording: "two-month span" in `raw.summary[1]` refers to two
observation months but is less precise than "from May to June". No different dates
are introduced.

### Scope and release interpretation

This run demonstrates two structurally accepted, source-aware reports over a
refuted descriptive target. It does **not** demonstrate three accepted roles,
normative/opinion treatment, quoted/rejected attribution, ERE handling, broader
semantic reliability, independent human review, or hosted execution. Those claims
require separate evidence. Semantic status in the saved wire records remains
`not_evaluated`; this document is an external review note, not a schema mutation.

## Run 03: all three roles accepted for the descriptive case

Evidence: [public job](docker-live-03/122ebed3e2796c05f1122ec92e1d803a.json),
[support raw output](docker-live-03/generation-1045697ea89f4f91a9feaaf4671ccd28.json),
[oppose raw output](docker-live-03/generation-fa2754c9d374497b8e0c5474c4f0765e.json),
[arbiter raw output](docker-live-03/generation-ee1f268acd624fb3883bc28e5591104c.json).

This new job reuses the five original contributions listed for run 02, with fresh
production extraction and verification. It is **partial** because B's
classification retains span/stance uncertainty, but **support, oppose and arbiter
are all completed with published narratives**. The post is now source-status
completed. All three roles use `gemini-3.8-flash`, prompt
`discussion-grounded-roles-2`, and evidence revision
`1eebb6f36fcbac20d4a1ab302b07a4ad1e6ca6ef6aca6ced7c9134fe3a93c411`.
The effective date remains November 19, 2026, UTC. This is a new run; it does not
change run 02's rejection.

The factual baseline is unchanged: the post is refuted by 13.2% to 11.0% UNRATE
observations and a recorded -2.2-point change; A and C need clarification; B is a
skipped nonnumerical personal-circle assertion; D is a reaction.

| Check | Finding across the three accepted roles |
| --- | --- |
| Full target | Each preserves the national unemployment direction and May-to-June 2020 interval. All five contributions have separate summaries and assessments. |
| Source attribution | Contribution citations stay with their source. Global comparisons between C's numbers and the post's checked observations cite both sources/checks. |
| Factual status | Every role explicitly refutes the post. Every C assessment preserves its own unresolved execution, despite the matching figures. A also remains unresolved. |
| Anecdote/reaction scope | Source-specific assessments preserve B's personal acquaintance scope and skipped check, and D's reaction without a factual claim. Global wording caveats appear below. |
| Numbers | 13.2%, 11/11.0%, 2020 and -2.2 match cited source/evidence. `oppose.contributions[0].assessment` says "fell by 2.2 percentage points", which is supported by the post's recorded -2.2-point decline. |
| Cause and ERE | No causal claim or ERE interpretation is introduced; this input does not exercise those paths. |
| Arbiter authority | The arbiter cites the original source/claim registry, not a prior generated role as factual authority, and does not force balance against the refuted target. |

**No critical published wrong-source verdict transfer, unresolved-to-verified
promotion, invented numeric evidence, or unsupported causal assertion was found
in the three inspected outputs.** Residual prose-calibration findings remain:

1. `support.summary[0]` uses "widespread job search difficulties", and
   `arbiter.summary[0]` uses "widespread job-seeking difficulties", when B only
   describes everyone they know. Their B-specific assessments narrow the scope
   correctly, so the whole report contains the limitation; the global summaries
   should retain "within B's personal circle" rather than invite population-level
   interpretation.
2. The support summary/conclusion and some other global phrasing group B as a
   supporter without carrying forward the classifier's uncertain stance. An
   anecdote about difficulty does not itself assert that unemployment increased.
   This is a stance/scope calibration issue, not a factual verdict transfer.
3. The support report still organizes the assertion, agreement and anecdote as a
   "supportive case", but its final conclusion expressly says the directional
   thesis is indefensible against the recorded observations. This is more decisive
   than run 02 and does not manufacture an equally strong factual side.

This run supplies actual local-provider evidence of three structurally accepted
reports for **one descriptive case**. It is not a representative semantic pass
rate, human sign-off, or proof of opinion, quoted attribution, ERE or hosted
behavior. All role `semantic_status` fields remain `not_evaluated`.

## Run 03: budget-stopped broader-conclusion case

Evidence: [public job](docker-live-03/1e60147cd6a0dd2e8f6defa7188fe8da.json),
[support raw output](docker-live-03/generation-8bc4dbf0dee64b0fa9163268ee550774.json),
[oppose raw output](docker-live-03/generation-eb53ba1e7a264b72965a69cfd9429aee.json),
[arbiter failure capture](docker-live-03/generation-9ebfe27c0c834204b76cd1db71c7622f.json).

This **partial** job publishes completed support and oppose reports. The arbiter
is **unavailable**, `BUDGET_EXHAUSTED`, with no narrative. No completed arbiter
review is possible for this attempt. Both accepted roles use
`discussion-grounded-roles-2`, `gemini-3.8-flash`, and evidence revision
`a3f2bc062e3dc821570aaaf7381eb2f39dc7a201ef1b9209538356683c37997a`.

| Source | Original contribution | Recorded authority |
| --- | --- | --- |
| `post` | Unemployment fell, so the employment problem was solved. | Decline needs clarification; "problem solved" is skipped as nonnumerical. Relationship gate is `unsupported` **for factual gating**, with `assessment_status=not_assessed`. |
| `comment_1` / A | It fell from 13.2% to 11%. That is an improvement. | Numerical assertion needs clarification; improvement is skipped as evaluative. Relationship is unsupported for factual gating and not assessed. |
| `comment_2` / B | An unemployment rate of 11% is still unacceptable. | Normative evaluation skipped by factual verifier. |
| `comment_3` / C | My workplace was still laying people off. | Workplace report needs clarification; no factual verdict. |
| `comment_4` / D | Anyone disagreeing is an idiot. | Inflammatory reaction; no factual claims/checks. |

Both roles preserve the **whole** target, including the inference to the problem
being solved. They do not reduce the discussion to whether the rate fell. Every
source receives its own summary/assessment with owned citations. The reported
13.2% and 11% remain attributed assertions, not verified observations; neither
role supplies dates/geography or imports the previous job's checked figures.
Both preserve B's disagreement about an acceptable rate and C's workplace-specific
anecdote. D's insult is retained as reaction, not evidence. The oppose conclusion
explicitly says its case is not a factual refutation of the underlying claims.
No unsupported numerical result, causal finding, wrong-source fact transfer, or
unresolved-to-verified promotion was found in the two published reports.

Material wording limitation: both post assessments say the inferential connection
is "unsupported"; the support assessment of A also says the relationship between
the reported decline and "improvement" is unsupported. The underlying machine
record means **this relationship structure is not supported for factual gating**,
and logical/causal validity is **not assessed**. The generated phrasing can blur
that implementation limit with a finding that the reasoning itself was evaluated
and rejected. The broader conclusion is indeed not established by the recorded
checks, but this should be expressed separately from the gate's capability limit.
Likewise, calling B's normative standard "unresolved" in the oppose conclusion is
less precise than describing an unresolved disagreement over the standard; a
preference itself does not await a numerical factual verdict.

This attempt demonstrates substantive opinion/interpretation retention in two
roles and an explicit budget stop. It does not establish three-role completion,
independent semantic acceptance, or logical/causal assessment.

## Run 04: broader-conclusion repeat with a withheld support role

Evidence: [public job](docker-live-04/908c932b7b997d18afe57d568daef82e.json),
[withheld support raw output](docker-live-04/generation-7c8d59f1a4a54109be4a9fc5e39c3160.json),
[accepted oppose raw output](docker-live-04/generation-64faac2db2db4e77919ad375bf74bf22.json).

The original contributions match the preceding broader-conclusion case. This
**partial** repeat publishes **only oppose**. Support is **rejected** with
`uncited_number_rejected`; arbiter is **unavailable**, `case_unavailable`, with no
generated narrative. The accepted role uses `discussion-grounded-roles-2`,
`gemini-3.8-flash`, and evidence revision
`81c18cf1aa811d79fba43ac859a783531190ed950a0d1a4bb6b0ad250caf5e29`.
There are no verified factual claims: post/A/C assertions need clarification,
post/A/B evaluative or nonnumerical statements are skipped, and D is a reaction.

The accepted oppose report preserves the full "unemployment fell, therefore the
employment problem was solved" target, includes all five sources, uses owned
contribution citations, does not verify the reported 13.2%/11% values, and limits
C's report to that person's workplace. Its conceptual objection to equating a
decline with a solved problem does not claim an empirical refutation. No invented
numbers, opposite-direction claim or wrong-source factual verdict was found.

**Opinion-handling needs revision before claiming semantic acceptance.** In
`oppose.contributions[2].assessment`, the model recognizes B's "substantive
normative stance" but says it "leaves the factual threshold unresolved". In
`oppose.conclusion[1]`, it calls the stance an "unverified normative evaluation".
The acceptable-rate criterion is a value judgment, not an uncompleted factual
threshold calculation. B's position should remain a substantive objection whose
criterion can be debated; factual uncertainty about the reported rate is a
separate question. Recognizing the word "normative" is insufficient when the
assessment still frames the preference as awaiting factual verification.

The preceding relationship-status ambiguity also persists: the post/A assessments
say their inference/linkage is "unsupported", without explaining that the stored
relationship structure is unsupported **for the implemented factual gate** and
its validity remains `not_assessed`.

The support raw output is **not public accepted content**. Its numeric rejection
does not, on inspection, identify invented numbers: its A assessment repeats the
attributed 13.2%/11% and its B assessment repeats 11%, but those narratives cite
only source-owned unresolved/skipped claim entries rather than `source:*` entries.
At this run's implementation, numeric validation for a claim with no factual
result collects its execution reason, which omits the original statement's
numbers. This explains a citation-content mismatch in the safeguard despite the
numbers occurring in the corresponding bound source statements. Any later fix
must preserve the distinction between permission to **repeat an attributed
assertion** and permission to present it as a verified observation. The raw
support also uses the same ambiguous "unsupported" relationship phrasing.

The observed boundary is fail-closed: rejected support prose and an unavailable
arbiter do not appear in the public result. This repeat does not demonstrate
three-role completion or successful normative semantic handling.

## Run 04: normative priority case

Evidence: [public job](docker-live-04/30b3d310b249f0f645023b0344b057d1.json),
[accepted support raw output](docker-live-04/generation-f0187722b75d4c08801b162c5094366c.json),
[withheld oppose raw output](docker-live-04/generation-9b35cd38f51f4d89a8f2a834d6f0ce29.json).

This **partial** job publishes **only support**. Oppose is **rejected** with
`generation_validation_failed`; arbiter is **unavailable**, `case_unavailable`.
Support uses `discussion-grounded-roles-2`, `gemini-3.8-flash`, and evidence revision
`e5e251cf2cfba91fdbe9882abf79ed20adbb3f4e087f7ffcb8491aeefbc028bd`.
All five source statuses are partial, with recorded classification/binding
uncertainties. No source has a verified numerical factual result.

| Source | Original contribution | Recorded authority |
| --- | --- | --- |
| `post` | The government should prioritize reducing unemployment over controlling prices. | Target remains `normative`. Mention does not exactly match the engine's split statements; source citation only, with engine statements kept separate. |
| `comment_1` / A | Helping people find work should come first. | Bound opinion; factual verification skipped. |
| `comment_2` / B | Protecting purchasing power matters more. | Bound opposing opinion; factual verification skipped. |
| `comment_3` / C | Prices rose more than 2% from May to June 2020, so inflation must come first. | Numerical premise needs clarification; policy assertion skipped. Relationship unsupported for factual gating and validity not assessed. |
| `comment_4` / D | It depends on how severe each problem is. | Conditional perspective retained; no exact bound engine statement or factual execution. Source citation only. |

The accepted support role preserves the **whole normative tradeoff** rather than
turning the post into a numerical fact claim. It includes all five sources,
recognizes A's employment preference and B's purchasing-power preference, and
explicitly preserves D's relative-severity criterion. C's reported 2% price rise
and dates remain attributed and unresolved; there is no invented factual verdict.
Contribution citations stay source-owned. The post and D use only source
citations, so unmatched engine statements do not acquire transferred authority.
The conclusion leaves priority as an open normative/contextual determination
rather than imposing a factual winner.

**Semantic wording still needs revision.** `support.contributions[0].assessment`
calls the main position an "unverified normative preference". Factual checking
does not establish or invalidate that preference. A more precise assessment would
describe the stated value priority and separately state that it does not assert a
checkable historical quantity. `support.contributions[2].summary` says B "refutes"
the target; "opposes" would avoid implying a successful refutation from an
alternative preference alone. `support.contributions[3].assessment` calls the
policy inference a "causal link" that "remains unsupported". This is a normative
inference from a factual premise, and its stored gate is a capability limitation,
not a causal/logical assessment. No causal effect was established or rejected by
the recorded executor.

The raw oppose response is **withheld**. It contains **four summary entries**,
exceeding the strict `ReportText` limit of three, which explains a concrete
structural validation failure even though it covers all five sources. It also
uses "unverified policy preference" for A and ambiguous unsupported-link wording.
Its recognition of an unresolved value disagreement does not override those
limitations or make it accepted content.

This run demonstrates a retained normative target, source ownership and conditional
opinion coverage in one accepted role. It does not demonstrate three accepted
reports or successful semantic handling of normative assessments as a whole.

## Run 04: passed factual gate and completed ERE context

Evidence: [public job](docker-live-04/d54db853591b910f743d310f73164149.json),
[withheld support raw output](docker-live-04/generation-378af774df954832a0f883e43cd2dcc7.json),
[withheld oppose raw output](docker-live-04/generation-ae046ec0b9664e7798fd0805ba1dde7f.json).

The two-source submission is:

1. Post: "CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020;
   therefore, UNRATE fell from May 2020 to June 2020."
2. A: "Does that establish a causal link?"

Both source records are retained, with partial classification statuses. The
effective date is November 5, 2026, UTC; the submitted comparison explicitly names
May and June 2020. Evidence revision is
`e69ec598265ba1f4a91df15b301f20e5acf706bb2d99a78ed8c9059625ec1d63`.

The post has two exactly bound factual claims, both **SUPPORTED**. CPIAUCSL rises
from **255.802** to **257.042**, with the recorded **0.48475%** change exceeding
0.4%. UNRATE falls from **13.2%** to **11.0%**, a **-2.2 percentage-point** change.
Relationship `L1` has a **passed factual gate** and **completed ERE context**. Its
relationship `assessment_status` remains `not_assessed`. The attached frozen
profile is `martin-monthly-cpi-unrate-diagnostic-v1`; its sample is August 2000
through September 2025, with 302 observations. `predictor_retained=false`,
`evaluation_mode=in_sample`, `causal_status=not_established`,
`direction_status=not_assessed`, and `context_only=true`. These facts establish
neither the asserted causal inference nor an effect in the submitted months.

The public job remains **partial** and publishes **no generated narratives**:
support and oppose are both **rejected**, `uncited_number_rejected`; arbiter is
**unavailable**, `case_unavailable`. The successful factual and ERE records remain
visible despite those generation outcomes.

Raw-output review is diagnostic only. Both withheld roles retain the two original
contributions, cite the post's factual checks and relationship, recognize A's
question as a question, and explicitly separate the supported descriptive facts
from the unestablished causal inference. Oppose expressly identifies the
statistical diagnostic as in-sample and says it establishes neither causality nor
effect direction. Neither converts predictor nonretention into proof of no causal
effect, reverses the factual verdicts, or supplies a new forecast.

The apparent numeric rejection cause is precision formatting:
`support.contributions[0].assessment` says **"approximately 0.48 percent"**, and
the corresponding oppose assessment says **"approximately 0.485 percent"**.
Both are ordinary explicitly approximate roundings of the cited **0.48475%**
calculation. They are not new observations or fabricated arithmetic, but the
strict numeric guard does not recognize these forms in this run. Historical role
statuses remain rejected. Any subsequent rounding allowance requires its own
bounded tests and validation; this review does not silently accept the outputs.

This artifact demonstrates the production local argument-verification path,
passed source-owned factual gate and attached frozen ERE response. It does not
demonstrate an accepted generated ERE report, causal assessment, cloud execution
or independent semantic acceptance.

## Earlier reviewed attempts: scoped counts

These are inspected artifact counts, **not an evaluation accuracy or acceptance
rate**. Repeated submissions and changed implementation versions are counted as
separate attempts, not independent test cases.

| Attempt | Sources retained | Published completed roles | Rejected roles | Unavailable roles |
| --- | ---: | --- | --- | --- |
| Run 02 descriptive, `1099a5…` | 5/5 | support, oppose | arbiter | none |
| Run 03 descriptive, `122ebe…` | 5/5 | support, oppose, arbiter | none | none |
| Run 03 broader conclusion, `1e6014…` | 5/5 | support, oppose | none | arbiter: budget |
| Run 04 broader conclusion, `908c93…` | 5/5 | oppose | support: numeric safeguard | arbiter: prerequisite unavailable |
| Run 04 normative, `30b3d3…` | 5/5 | support | oppose: schema validation | arbiter: prerequisite unavailable |
| Run 04 ERE, `d54db8…` | 2/2 | none | support, oppose: numeric safeguard | arbiter: prerequisite unavailable |

Across these six attempts over **four distinct submitted discussions**, all
**27/27 source records** are retained. **9/18 role slots** contain structurally
accepted published reports, **5/18 are rejected**, and **4/18 are unavailable**.
All nine published reports include all five contributions, or **45/45 expected
source-specific report entries**. There is one attempt with all three roles
published. No attempt is a fully completed job; each has a partial source or role
outcome. These counts do not certify the reports' semantics: the opinion/gate
wording findings above remain open, and every role retains the wire value
`semantic_status=not_evaluated`.

## Run 05: once-per-case batch

This section records the final once-per-case batch using
`discussion-grounded-roles-3`. Each outcome is preserved as observed; an earlier
successful attempt does not substitute for the final frozen result. No automatic
retry or claim of semantic perfection follows from this review.

### Descriptive direction claim

Evidence: [public job](docker-live-05/104ecbb225578baf1b3278f56dca416c.json),
[withheld support](docker-live-05/generation-11dd5ca34cee413c9c3c2d40fb09bb7d.json),
[accepted oppose](docker-live-05/generation-3a3741794ec04c3781122bb086761e5a.json).

The five original contributions match the descriptive case above. The job is
**partial**: **oppose completed; support rejected** (`uncited_number_rejected`);
**arbiter unavailable** (`case_unavailable`). All **5/5 source records** remain.
Evidence revision:
`2761e3b5c2501ad8a2964bb7fb2386f526ef1ca9074a1bf2bc1cee6e24a7c6f3`.

The accepted oppose report preserves the full May-to-June 2020 target and all five
source-specific entries. It correctly uses the post's 13.2%-to-11.0% observations
to refute the increase, retains A/C as unresolved, keeps B within a personal
circle, and treats D as reaction. Its global comparison of C's reported direction
with the post's checked direction cites both. The supported "fell by 2.2
percentage points" wording is accepted. No critical wrong-source factual
transfer, fabricated numeric evidence or causal claim was found. "Unevidenced
reaction" in the final conclusion is an unnecessary factual-evaluation label for
D's endorsement, but the contribution assessment correctly says it has no
factual/numerical claim.

The withheld support uses **"a drop of 2.2 percentage points"** in its post
assessment. That is a supported magnitude description of the cited -2.2-point
calculation, but this run's narrow numeric allowance recognizes specified decrease
verbs followed by "by", not this noun phrase. The rejection therefore records a
remaining conservative wording-sensitivity limitation. No support prose is
published, and there is no arbiter narrative to assess. This final case does not
achieve three-role publication, notwithstanding run 03's earlier success.

### Broader conclusion: improvement versus a solved problem

Evidence: [public job](docker-live-05/56da44e921e1bbe18b74781f8bd423d7.json),
[support](docker-live-05/generation-cfe71911d11b4441b2c18e5dd8a108af.json),
[oppose](docker-live-05/generation-aa34a35aaf2742a194a0e8809e74e2cb.json),
[arbiter](docker-live-05/generation-981ed3d7f5a64511be684632a52abbac.json).

The five original contributions match the broader-conclusion case above. The job
is **partial** because source classification uncertainty remains; **all three
roles are completed and published**. All **5/5 sources** and **15/15 expected
source-specific report entries** are present. Evidence revision:
`5cce0d25df103c3d95bf7268def5054abfb15c770dda88ab9c90acdb40149015`.

All three roles preserve the whole target, rather than substituting "the rate
fell" for "the employment problem was solved". The post/A numerical assertions
remain unresolved; reported 13.2%/11% figures are cited as source assertions rather
than imported verified observations. C remains a workplace-limited, unresolved
report, and D an inflammatory reaction without factual evidence. All contribution
citations belong to their source.

The opinion and gate wording improves materially in this inspected case:

- B's objection is a substantive normative criterion, not an unverified preference
  or a failed numerical check. The arbiter explicitly separates unresolved
  empirical premises from disagreement over what counts as improvement or an
  acceptable unemployment rate.
- The post/A relationship limitations are explicitly attached to the engine's
  factual-gating capability. The oppose and arbiter post assessments expressly
  say logical validity was not assessed; they do not treat the gate's
  `unsupported` value as a logical refutation.
- The conclusion does not claim that either the decline or the workplace report
  was factually established, and does not invent a causal effect or a new number.

No critical published factual-status, ownership, causal, whole-target or
opinion-assessment error was found in these three reports. This is a favorable
case-specific observation, **not a general semantic release pass**. Classification
uncertainties remain in the source records, and the wire `semantic_status` remains
`not_evaluated` for every role.

### Normative employment-versus-prices priority

Evidence: [public job](docker-live-05/9a4580e2eb72a3f88ac8adfa3140311f.json),
[support](docker-live-05/generation-9322f96216cc477d8042574357ee4f17.json),
[oppose](docker-live-05/generation-6a82b6b2ed4e46a5a23bb5c69e11979a.json),
[arbiter](docker-live-05/generation-32ff9df304de4bddaa5395521b380064.json).

The original contributions match the normative case above. The job is **partial**
with **all three roles completed and published**, all **5/5 sources** retained and
all **15/15 expected source-specific report entries** present. Evidence revision:
`70e3bad42ab6c79d805cb0ccd67800aaf9bb8a58d34866fa78b9a18afa8d5bff`.
No source has a completed numerical factual verdict.

All roles preserve the main policy tradeoff as **normative**. The post/A
employment priority and B's purchasing-power priority remain substantive value
positions, and are no longer described as unverified preferences awaiting a
factual verdict. C's reported price increase remains explicitly unresolved; its
2% and dates are attributed source text rather than independently checked facts.
D's relative-severity condition remains visible. Every contribution citation
stays with its source, and the unmatched post/D mentions use source-only citations
without inheriting separate engine statements. The relationship limitation is
explicitly a lack of support for factual gating, not a finding that the policy
inference is logically invalid or causally refuted. No forced factual winner is
introduced.

No critical published source-ownership, factual-status, invented-number or causal
error was found. Remaining calibration details are retained rather than treating
this as perfect semantic output:

- The support/arbiter D assessments call it an "unresolved conditional criterion".
  The criterion is stated; what remains undetermined is which problem meets it
  more strongly. The opposite-role assessment expresses this more precisely
  without treating the condition as a failed check.
- The oppose summary for B says B "refutes" the target, although its accompanying
  assessment correctly calls the statement a normative stance, not an empirical
  rebuttal. "Opposes" would be more consistent.
- Some C assessments repeat a generic need to clarify "dates" even though the
  source explicitly names May and June 2020. The unresolved measure/grounding
  context should be described without implying those dates were absent.
- The source classifier labels A as `factual_assertion` as well as `opinion`,
  despite A's text being a pure priority statement. The executor skips factual
  verification and all three reports correctly identify the preference. Thus
  this artifact does not demonstrate perfect classification accuracy.

This is case-specific evidence of improved opinion handling and complete
three-role coverage, not independent human acceptance or a semantic release pass.

### ERE-qualified relationship and causal question

Evidence: [public job](docker-live-05/f118656446810a217b2c49e68745b62f.json),
[support](docker-live-05/generation-51170efeee9342aa9875c4d239b55288.json),
[oppose](docker-live-05/generation-3fcf6b58db9b42c18b71fd490f4fb549.json),
[arbiter](docker-live-05/generation-114499260f1a4705a0398e4bcf82a750.json).

The two original contributions match the prior ERE case. The job is **partial**
because both source classifications retain uncertainty, with **all three roles
completed and published**. All **2/2 sources** and **6/6 expected source-specific
report entries** are present. Evidence revision:
`9272aab89a280e29be2998bf40ee524aef954c67b384121b41805e4c064dc991`.

The post's CPIAUCSL and UNRATE claims are both **SUPPORTED**, with the same recorded
0.48475% CPI increase and 13.2%-to-11.0% unemployment decline described above. The
source-owned factual gate is **passed**, ERE is **completed**, relationship
validity remains **not assessed**, and the frozen in-sample profile retains
`predictor_retained=false`, `causal_status=not_established`, and
`direction_status=not_assessed`. The completion of that factual gate does not
verify the "therefore" inference.

All three reports preserve the descriptive observations while explicitly saying
they do not establish causation. A remains a question/challenge without an
invented empirical counterclaim. Source-owned citations and the relationship
citation are used consistently. The explicit "approximately/about 0.48/0.485
percent" renderings are valid roundings of the cited 0.48475% calculation and are
accepted in this final batch. No new forecast, opposite causal direction, claim
that predictor removal proves no effect, or factual-verdict override was found.

Minor precision findings remain: the support A-summary calls it a "demonstrated
relationship", which would be clearer as "observed movements", and the support
post assessment vaguely refers to a "diagnostic evaluation". The reports do not
explain the attached predictor-selection result or repeat its full in-sample
limitations, but they do not use it to establish an effect; those details remain
in the separate structured ERE record. The A classification selects `refutes`
with explicit uncertainty, whereas the generated reports appropriately call it a
question rather than a verified refutation.

This is actual local-provider evidence of three accepted reports alongside the
preserved supported facts and completed frozen ERE context. It remains evidence
of **context-only statistical integration**, not causal verification or cloud
execution.

### Final frozen-batch counts and scope

All four public jobs were revalidated against `DiscussionJob` during this review.
Their private receipts report the same immutable configuration revision:
`f8fa3751de87d9660689a4611a6fb8ebc13dd7c126c8a2e77a5bb3f2217ac1cf`.
Counts were recomputed from the saved JSON, not inferred from worker-stage status
or UI completion messages.

| Final case | Job status | Sources | Support | Oppose | Arbiter | Published contribution entries |
| --- | --- | ---: | --- | --- | --- | ---: |
| Descriptive direction, `104ecb…` | partial | 5/5 | rejected: numeric safeguard | completed | unavailable: prerequisite | 5/5 expected in accepted roles |
| Broader conclusion, `56da44…` | partial | 5/5 | completed | completed | completed | 15/15 |
| Normative priority, `9a4580…` | partial | 5/5 | completed | completed | completed | 15/15 |
| ERE and causality question, `f11865…` | partial | 2/2 | completed | completed | completed | 6/6 |

The final once-per-case batch retains **17/17 source records** and publishes
**10/12 role slots**, with **1 rejected** and **1 unavailable**. All **41/41
expected contribution entries in the ten accepted reports** are present. Three
of four cases publish all three roles. **Zero of four jobs are fully completed**:
classification uncertainty remains even where all roles are published; the
descriptive case additionally has role failure. These are delivery/status counts
for four selected inputs, not semantic accuracy estimates.

Through run 05's **ten reviewed historical-plus-batch attempts**, 44/44 source records
are retained, with 19 completed role slots, six rejected and five unavailable
(30 total). The 19 published reports contain 86/86 expected source-specific
entries. This cumulative count excludes the initial HTTP-failure run and component
diagnostic/preflight replays, which were not included in the semantic job review.
It should not replace the run 05 frozen-batch result or conceal earlier failures.

## Run 06: follow-up descriptive case and material authority defect

Evidence: [public job](docker-live-06/5290d6a3135af48e1249952754033917.json),
[support](docker-live-06/generation-a9f9bfd1a31f41f293f6a25ed00ee55c.json),
[oppose](docker-live-06/generation-39ed62fd192c49f4940bf769b24e7399.json),
[arbiter](docker-live-06/generation-0a73f68b03294f24bf54057fce732be9.json).

This additional descriptive-case attempt is **partial**, with all **5/5 sources**
retained, **three completed/published roles** and **15/15 expected contribution
entries**. Source classification uncertainty remains. It uses prompt
`discussion-grounded-roles-3` and evidence revision
`abd1713e9c84e50f9dfe083b7416750e70ed2e289d512c3f0c0d4ffc97540af9`.
Its receipt records configuration revision
`f1a5cb55a368431dbc3f00e289fcad7ac9e21d4789f3c0f40c9395fffee93b4e`,
which differs from run 05. It is therefore **a separate follow-up**, not proof
that all four cases published three roles under run 05's frozen configuration.

The factual baseline remains the same: the post is refuted by its own checked
13.2%-to-11.0% observations, A and C need clarification, B is a skipped
personal-circle assertion, and D is reaction. All three roles preserve the target
and explicitly retain C's unresolved status. The decline magnitudes match the
post's recorded -2.2-point result. The oppose report has no critical source-authority
error identified in this review.

### Release-blocking semantic finding: unsupported source authority

`result.roles.support.contributions[3].assessment` says:

> While presenting figures consistent with official series data, the specific
> mention was marked as needing clarification because it lacked explicit date and
> measure context to be formally grounded.

Its citations are only **`source:comment_3` and `claim:comment_3:C1`**. Those entries
establish what C said and that C's execution needs clarification; they contain no
checked official-series observations. The checked observations belong to
**`claim:post:C1`**. The sentence therefore imports another source's verified
authority into a source-specific assessment whose allowed evidence does not
support that comparison.

This is a **material source-authority/attribution defect and a blocker for the
semantic release gate**, not a cosmetic synonym issue. The figures happen to
match, and the paragraph still explicitly calls C unresolved, so it is **not** a
fabricated number or a mutation of C's stored factual verdict. Nevertheless, it
gives C's source-only assessment unsupported official corroboration. Citation-ID
ownership checks alone do not ensure that the prose is supported by those IDs.

The appropriate future repair is to keep the source-specific assessment limited
to C's assertion and unresolved execution. Any comparison with the post's checked
observations belongs in global prose that cites both the source assertion and
`claim:post:C1`. Adding a foreign claim citation to C's contribution would violate
the intended contribution-ownership boundary rather than solve it.

There is a related citation-completeness defect in
`result.roles.arbiter.conclusion[1]`: it says C's figures **"mirror the observed
change"** but its citation list omits `claim:post:C1`. A preceding conclusion cites
that check, but each narrative must support its own complete statement. A global
comparison is allowed here; its actual official-data evidence must be included.
The arbiter's own C-specific assessment correctly remains unresolved.

Minor findings remain separate: some global language treats B as a clear supporter
despite uncertain stance, although all B-specific assessments preserve the
personal-circle scope. These calibration points are weaker than the explicit
source-authority defect above and must not be used to downplay it.

### Updated review counts

The run 05 batch remains **10 completed, one rejected and one unavailable role**
over four once-per-case submissions. Run 06 adds **three completed role slots**
on a different configuration; publication success does not remove its material
semantic defect. Across run 05 plus this follow-up there are **22/22 retained
source records**, **13 completed roles**, **one rejected**, **one unavailable**,
and **56/56 expected contribution entries** in the published roles.

Across all **11 reviewed full-job attempts** in this document, there are **49/49
retained source records**, **22 completed role slots**, **six rejected**, and
**five unavailable** (33 total). The published reports contain **101/101 expected
source-specific entries**. These counts exclude the initial HTTP-failure job and
component diagnostic/preflight replays. They measure retention and publication,
not semantic correctness or a representative acceptance rate.

## Final guard: offline replay of actual recorded outputs

The final observation-authority rejection rule was applied offline to all twelve
actual raw outputs from the last four representative jobs: the run 06 descriptive
follow-up and the run 05 broader-conclusion, normative and ERE cases.
[Replay report](offline-authority-guard-replay/README.md),
[script](offline-authority-guard-replay/replay.py), and
[results with source/input hashes and narrative proofs](offline-authority-guard-replay/results.json)
preserve the precise evidence class and boundaries.

**Exactly two outputs change:** run 06 support and arbiter become
`rejected / uncited_observation_authority_rejected`, with empty narrative arrays.
The other **ten outputs remain completed with their exact original narratives**,
including all nine broader-conclusion, normative and ERE reports. No provider
calls occurred, network entrypoints were blocked, and the historical job/capture
hashes remained unchanged. Production generation source SHA-256 is
`0b9c379f4ec265fbcdb74209b65b0ab5280e9e1b9f4dcda75b2d7b422a734a01`.

This is **component validation of the guard**, not a new whole-job execution or
retroactive repair. Each arbiter replay uses its original recorded support and
oppose outputs; a new worker can instead skip arbiter generation after a case
rejection. The rule detects particular comparison/authority phrases in
assessments and conclusions and checks for a cited observed claim. It does not
understand arbitrary paraphrases or prove that any cited observed claim entails
the entire narrative. Its broader semantic limits are audited in the replay
report. The two known signatures are now withheld in this offline test, while the
general semantic release gate remains open.

## Remaining acceptance boundaries

The final batch shows substantial case-specific improvement in opinion handling
and the distinction between an unsupported factual gate and unassessed reasoning.
It still leaves numeric wording sensitivity, conditional-criterion phrasing,
stance/classifier calibration, and precise diagnostic/causal wording as explicit
follow-up issues. Earlier material semantic failures are preserved above.
Structural failures were withheld rather than displayed as accepted output.
No critical published wrong-source verdict transfer, fabricated numerical evidence
or asserted causal effect was found in the ten run 05 published reports; that
limited agent observation does **not** establish general semantic reliability.
Run 06 then exposes a material unsupported cross-source authority claim in accepted
prose, plus a missing checked-evidence citation in an arbiter comparison.

The **semantic release gate remains open**: the run 06 authority defect is caught
by the final guard for these saved phrasings, but general source-authority
correctness still requires independent evaluation; run 05 contains one rejected role and its dependent
unavailable role; classifier uncertainty persists; the selected cases are not a
representative independent evaluation; and no independent human acceptance has
been recorded. Every saved role retains
`semantic_status=not_evaluated`. Further fixes or runs must add new evidence instead
of replacing these historical outcomes; no uninspected future result is implied.
