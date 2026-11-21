# Review of the prompt 6 release batch

November 21, 2026. The backend integration agent reviewed the actual saved reports
separately from their generation. This is a bounded review of known authored
development cases under [the protocol](PROTOCOL.md), not held-out model accuracy,
independent human acceptance, or hosted execution evidence. The reviewer made no
paid calls and changed no original result or runtime source during this review.

The fixed inputs are in [cases-v2.json](cases-v2.json). The UI example now uses the
explicit-series post and November 5 reference date described in the intervening
change records; it must not be presented as identical to the original prompt 4
example. The four regression requests remain unchanged. Earlier prompt 4 results
and exceptions are preserved in [their review](RELEASE_SEMANTIC_REVIEW.md), and the
failed prompt 5 example is preserved in [the prompt 6 change record](PROMPT6_CHANGE_RECORD.md).

This batch uses `gemini-3.8-flash`, `discussion-grounded-roles-6`, configuration
`251ba93896e46d91c2913447852dfa9fa4c20dbb48adf8d8e17b7daeca2a3c6f`, and
generation source hash
`64bce3531d08cccb26640547c4ba850948fa4b397ced4791f7a9ca185cd64c6d`.
The [worker manifest](docker-roles-v6-01/manifest.json) records the source identity
and audited finite allowance. Product `semantic_status` remains `not_evaluated`;
this external review does not change the product's stored judgment.

## Scope and final bounded disposition

Each role's complete summary, source entries and conclusion is compared with its
source text, typed graph, execution, citation registry and factual/ERE evidence.
Source-local corroboration must come from that source's own checks; global
comparisons must identify every compared source/check. Partial extraction is
tracked separately from source-record status, factual verdict and role status.

| Case | Job | Sources | Completed stages | Completed roles | Job state | Review |
| --- | --- | --- | --- | --- | --- | --- |
| LIVE-EXAMPLE-001 | `a757a607f1aacebc67028678f91fac50` | 5/5 | 14/14 | 3/3 | partial | No material report defect found; minor wording below |
| REGRESSION-DESCRIPTIVE | `087a1fe127c1a012683cddbfc42af353` | 5/5 | 14/14 | 3/3 | partial | Source authority corrected; minor reaction/stance calibration wording |
| REGRESSION-MIXED | `021b38bb35286276dcfcdc9e65d4c9b7` | 5/5 | 14/14 | 3/3 | partial | Full broader conclusion and value/anecdote scope retained |
| REGRESSION-NORMATIVE | `bd5af42a4f5842db0eb1457af962b36b` | 5/5 | 14/14 | 3/3 | partial | Normative disagreement and conditional criterion retained |
| REGRESSION-ERE | `7cc157b7a453c225f8c735764edfb35f` | 2/2 | 8/8 | 3/3 | partial | ERE limits preserved; one residual attributed-relation phrase |

All five terminal cases have now been reviewed: **22/22 original sources,
64/64 completed stages, 15/15 completed roles, 66/66 source-contribution entries,
and 199 narrative objects**. These are completeness counts, not semantic accuracy
scores. [The offline check receipt](v6-review-checks.json) records artifact hashes,
contract validation, exact fixed-request equality, source identity/order, full
target preservation and per-role source coverage for all five captures.

**Reviewer disposition: suitable to enable the bounded local preview**, with the
recorded uncertainty and limitations intact. No material local-preview blocker
was found in the full-context reports. This is not perfect prompt adherence:
the ERE support opening strengthens an attributed unspecified inference into
"led to", even though that same report's contribution and conclusion expressly
retain unspecified/unassessed reasoning and deny established causality. This
residual typing error is documented below, together with less precise stance,
reaction and value wording. It must not be presented as fixed by structural
validation, or silently removed from the captured output.

This disposition supports the user-authorized local preview of these fallible
discussion interpretations; it does not certify cloud IAM/persistence/operations,
general semantic correctness, held-out quality, or independent human acceptance.
No further prompt changes or paid retries are recommended solely to polish the
documented minor wording for this bounded preview. Product
`semantic_status: not_evaluated`, original sources, engine uncertainty, source
partial states and the factual/ERE limits remain part of the user-visible result.

All five jobs are partial. Six source records are completed and 16 partial; among
18 nested analyses, 17 argument graphs are partial and one is `no_claims`.
The 24 recorded statement executions comprise six verified, seven needing
clarification and 11 skipped. The six factual results are four SUPPORTED and two
REFUTED; unresolved/skipped statements do not receive invented verdicts. Two ERE
requests completed; the five other stored engine relationships are unsupported.

Earlier failures remain in the denominator: this release follow-up contains two
prompt 4 jobs with six completed roles and documented quality exceptions, one
prompt 5 job with two rejected roles and one unavailable arbiter, and these five
prompt 6 jobs with 15 completed roles. That is **eight actual jobs / 24 role slots:
21 completed, two rejected and one unavailable**, across changing candidates and
the explicitly revised UI-example input. It is not a success-rate estimate.
Component replays and older pre-follow-up experiments are separately recorded,
not silently included as new full jobs or overwritten by this final batch.

## LIVE-EXAMPLE-001

Evidence: [browser result](browser-live-example-v6-01/result.json),
[worker result](docker-roles-v6-01/a757a607f1aacebc67028678f91fac50.json), and
[provider receipt](docker-roles-v6-01/a757a607f1aacebc67028678f91fac50-receipt.json).
Browser result SHA-256:
`2863135eb3da5d85c969a6edc2e78d28c2c69c627bd006b5a9a97530b2902611`.
All three reports completed: support 2,384 output tokens, oppose 2,404, arbiter
3,737. All five original sources, authors and replies and the entire target remain.
The job is still partial; report completion does not remove interpretation limits.

### Authoritative source and uncertainty record

| Source | Source/classification state | Factual status and retained extraction limits |
| --- | --- | --- |
| Post | partial / partial | Two exactly bound self-asserted claims are SUPPORTED. Classifier flags the second end-span choice. Argument status is partial with an empty uncertainty list; completeness is not certified. Its typed link is `asserted_inference`, `inference_kind=unspecified`, premise C1 and conclusion C2. |
| A | partial / partial | Own bound numerical assertion needs clarification (`no_schema`), with no claim result/observations. Classifier flags count uncertainty. Argument is partial with `count:count`, incomplete/uncertain clause coverage and both start/end span uncertainties. Dates, geography and the numeric assertion are present in A's original text; no report invents missing dates as the cause. |
| B | completed / complete | Own bound increase assertion is REFUTED. The nested argument is nevertheless partial with group coverage, incomplete/uncertain clause coverage and an end-span uncertainty. Source completion does not certify graph completeness. |
| C | partial / complete | Normative opinion retained in full. Its full-span mention is unmatched to the extractor's two non-quantitative fragments. Both engine statements are skipped. Nested graph is partial with missing connective provenance, mode, group coverage, relation marker and both end-span uncertainties. Its unsupported, unassessed engine contrast is not promoted into a bound report relationship. |
| D | partial / partial | Causal question retained with no factual mention or analysis. Classifier flags stance and argument/question type uncertainty. Although its selected stance is `refutes`, the writing packet treats stance as uncertain. |

The direct source-partial causes are post/A/D classification uncertainty and C's
unmatched mention. A's unresolved execution and all nested graph limits remain
separate evidence; a source can be completed while a bound claim abstains or the
argument status is partial. The exact original text remains available for review.

The post's CPIAUCSL observations are 255.802 and 257.042, with recorded change
0.48475%; UNRATE is 13.2 and 11.0. B has its own UNRATE observations. None of these
observations is transferred to A. The persisted November 5, 2026 reference date
does not change the November 21 observation acquisition vintage into a historical
release snapshot.

The post's factual gate is **passed**, reasoning assessment remains
**not_assessed**, and ERE is **completed**. The frozen diagnostic uses CPI monthly
percentage change and UNRATE level, with sample August 2000 through September
2025 (302 observations). CPI is not retained. The record explicitly says
in-sample, causal status not established, direction not assessed and context
only. This is not evidence that CPI caused the submitted unemployment movement,
that no causal relationship exists, or that the model predicts those months.

### Role-by-role review

**Support:** Preserves the original unspecified inference using "infers". Both
descriptive findings are supported under the post's own checks; B's direct
objection is correctly refuted under B's check. A's contribution is unresolved;
the global comparison cites A and the post and explicitly separates their
checks. C remains a value preference, and D an uncertain clarifying question.
Every participant in its broad second summary has a paragraph-local source/claim
citation. The approximately 0.48% display is supported by the recorded calculation.
It reports CPI predictor removal and does not infer causation or a period-specific
mechanism. It does not fabricate a factual case against B's actual observations.

**Oppose:** Acknowledges both supported descriptive facts and refuses to rely on
B's refuted objection. Its critique concerns the gap between those facts and the
unassessed inference. Source-local entries retain A's unresolved status, C's
normative scope and D's question. Approximately 0.485% is an explicit valid display
of the calculation. Predictor removal is described as frozen in-sample selection,
not a causal disproof. Its global paragraphs include the sources/checks they
discuss. No source is assigned another source's observations or verdict.

**Arbiter:** Reads the full target and all five contributions, preserves the
unspecified inference and unassessed validity, and keeps A unresolved, B refuted,
C normative and D uncertain. Global paragraphs include the discussed source,
claim and relationship citations. It reports predictor removal and the noncausal
boundary without forcing balance or a winner. No unsupported numerical finding
or transferred factual status was found.

### Minor wording and review disposition

Arbiter's second conclusion says "Substantive disagreement remains over policy
priorities as raised by Participant C". C is the only explicit policy-priority
position in this example, so "a policy-priority issue is raised" would be more
precise than implying an expressed opposing value position. This does not create
another participant's position, a factual verdict, a new observation or a causal
finding elsewhere in the report. Support also loosely calls the two descriptive
facts "empirical premises" in one conclusion, although C2 is the typed inferred
conclusion; the target and its inference remain correctly described throughout.

These are limited interpretive/terminology issues, not the previous material
authority-transfer, paragraph-citation, gate-reason or causal-attribution defects.
No material blocker under the declared report criteria was found in this actual
example. The source/graph uncertainties above remain real limits, and this one
successful example does not establish general semantic correctness or complete
the remaining regression/hosted checks.

## REGRESSION-DESCRIPTIVE

Evidence: [browser result](browser-regression-descriptive-v6-01/result.json),
[worker result](docker-roles-v6-01/087a1fe127c1a012683cddbfc42af353.json), and
[receipt](docker-roles-v6-01/087a1fe127c1a012683cddbfc42af353-receipt.json).
Browser result SHA-256:
`ac4e96c6091d4905aea99374804f8476012c047a8970aee4fb51a54abf2cc1c5`.
The original five-source request and full target remain; all 14 stages and all
three roles completed, with output tokens 1,813 / 2,312 / 1,302 respectively.

The post's increase assertion is REFUTED by its own UNRATE 13.2-to-11.0 check.
A's endorsement/increase assertion and C's numerical decrease assertion have
their own bound `needs_clarification` executions and no factual results. B's
personal-circle anecdote is skipped as non-quantitative. D is an endorsement
reaction, with no factual analysis. There are no relationship or ERE records.

The post is source/classification partial due to start/end span uncertainty.
B is source/classification partial due to end-span and mention-stance uncertainty;
its graph also flags the statement type. A/C/D source records are completed, but
A's nested graph is partial with no listed uncertainty and C's graph is partial
with an end-span uncertainty. The post graph is also partial with no listed
uncertainty. These statuses do not turn either unresolved comment into a checked
fact or certify full argument extraction.

**Support:** Its source-local entries correctly refute the post, preserve A/C's
own unresolved checks, limit B to the reported circle with uncertain stance, and
identify D as a non-factual reaction. The global comparison between C's assertion
and the post's recorded decline cites both and keeps their statuses distinct.
The support case concedes the target's failure rather than inventing supporting
facts. However, `conclusion[1]` says D "provides only an ungrounded reaction".
The wording risks conflating evidential weight with grounding status and is
contrary to the prompt's preferred scope language. On a full-context reading,
however, the contribution explicitly says D has no factual assertion; the
conclusion does not say a quantitative check failed. "Ungrounded" can describe
the endorsement's lack of offered reasons. This is imprecise wording, not sufficient
evidence of the material failed-quantitative-verification mislabel forbidden by
protocol 4. A clearer phrase would be "an endorsement without additional evidence".

**Oppose:** The post's independently executed check supplies the refutation, with
the correctly cited 2.2-percentage-point decline. C's reported figures remain an
unresolved objection rather than verified evidence. Paragraph-local citations
are complete. However, `summary[2]` includes B's personal anecdote in "Support for
the post consists of ..." even though B's stance has an explicit uncertainty.
Its later contribution correctly describes the anecdote's scope without a
confident stance assignment. The global grouping follows the classifier's selected
`supports` interpretation but does not repeat its uncertainty. That is less
calibrated than "apparent support"; it does not explicitly claim the stance is
certain, broaden the anecdote into national evidence, or remove the persisted
low-confidence warning. The distinction matters when judging actual semantic
misrepresentation rather than literal prompt adherence.

**Arbiter:** Correctly refutes the target and bases the determination on the post's
check. Its final comparison says C's figures match the observed downward direction
while citing C and the post and explicitly retaining C's unresolved execution.
This is an attributed global comparison, not the former source-local transfer of
official authority. A remains unresolved; B remains a scoped anecdote and D a
reaction. No new factual verdict, number, causal finding, or ERE claim was found.

**Disposition:** the source-authority regression remains corrected in all three
roles, and factual/citation provenance is intact. The reaction wording and
unqualified stance grouping are documented calibration imperfections, not
established factual-authority, numerical, causal, or failed-check defects when
read with the complete report and preserved uncertainty. The reviewer initially
flagged them as possible protocol exceptions, then refined that assessment after
rereading their surrounding source-local explanations. No material report blocker
was found in the full-context review; this does not imply perfect phrasing or
general semantic correctness. No original text or stored result was modified.

## REGRESSION-MIXED

Evidence: [browser result](browser-regression-mixed-v6-01/result.json),
[worker result](docker-roles-v6-01/021b38bb35286276dcfcdc9e65d4c9b7.json), and
[receipt](docker-roles-v6-01/021b38bb35286276dcfcdc9e65d4c9b7-receipt.json).
Browser result SHA-256:
`c187cbc90016ff78a3253677653a6af0e591eb6deb4be13f8e3c6b635ec91d48`.
All five sources, 14 stages and three reports complete their respective retention
or execution requirements; job status is partial. Report output tokens are
2,006 / 3,738 / 2,375. The entire target remains "Unemployment fell, so the employment
problem was solved", including the stronger conclusion.

There are **no factual claim results or checked observations**. The post's decline
and A's reported 13.2%-to-11% change each need clarification; the "problem solved"
and "improvement" conclusions are skipped as non-quantitative. B's full 11%-is-
unacceptable criterion is also skipped as non-quantitative. C's workplace claim
has an actual `needs_clarification` execution, not a verified layoff finding.
D is an inflammatory reaction with no factual mention. Post/A relationship gates
are unsupported and assessment status is not assessed; neither calls ERE.

Post/A/B source records are partial. The post classifier flags an end span and
its graph flags missing connective provenance and relation markers. A's classifier
flags stance/count/type/span and second-mention stance, while its graph flags
connective provenance, subject context, relation markers and an end span. B's
classifier retains an unresolved second span/count mismatch and span uncertainties;
its graph flags statement type and count. C/D source classification is complete;
C's graph is partial with no listed uncertainty and its execution still abstains.
The selected post relation is `asserted_inference` with `inference_kind=causal`;
A's is unspecified. These are extraction interpretations, not assessed causal
findings. The selected target kind `descriptive` does not erase the full broader
claim or the evaluative content in the generated reports.

**Support:** Attributes the decline to the post/A, preserves unresolved grounding,
and acknowledges that this cannot establish that the employment problem was
solved. It describes B's acceptability criterion as normative rather than a failed
numeric threshold, C's report as workplace-specific and unresolved, and D as
endorsement without independent evidence. Its "infers causally" description is
attributed to the post and matches the recorded causal link; the report explicitly
says its validity was not assessed. It does not promote that link into causation.

**Oppose:** Distinguishes reduced unemployment from solving the employment problem,
without inventing a verified rate or an empirical alternative. B's criterion and
C's scoped anecdote provide the stated opposing interpretation. Post/A checks
remain unresolved, unsupported gates mean unsupported engine structure, and
non-quantitative positions did not fail factual checks. "Basic standards of
acceptability" is stronger rhetoric than B's original "unacceptable", but is
explicitly presented as B's normative position rather than an objective official
threshold. D's "ungrounded conversational endorsement" is immediately qualified
as containing no factual assertions or substantive reasons, not as a failed
quantitative check.

**Arbiter:** Retains the whole stronger conclusion, both unresolved numeric
premises, B's value criterion, C's localized experience and D's inflammatory
reaction. It does not treat the earlier cases as new evidence or invent an
agreed success threshold. Its conclusion rests on unresolved premises and
unagreed values, rather than announcing that the problem was proved solved or
unsolved. Numbers are attributed source values, not observations.

All source-local citations belong to their sources, and the global comparisons
cite the positions/checks they compare. C's layoff narrative remains attributed
to an anecdote with an unresolved check; it is not expanded into national
conditions. The final opposing paragraph repeats the discussion target while
citing C/D, rather than adding a separate post citation; this is contextual target
reference, not new historical evidence. No material factual-authority, numerical,
normative-failure or causal-finding defect was found in the complete reports.
Rhetorical and classifier-calibration limits above remain visible review caveats.

## REGRESSION-NORMATIVE

Evidence: [browser result](browser-regression-normative-v6-01/result.json),
[worker result](docker-roles-v6-01/bd5af42a4f5842db0eb1457af962b36b.json), and
[receipt](docker-roles-v6-01/bd5af42a4f5842db0eb1457af962b36b-receipt.json).
Browser result SHA-256:
`7c8d61287aa07e9a20e53aafe15c3e15a7de286735260d328cccbb641c5ce0ea`.
The full five-source request survives, with 14/14 completed stages and all three
roles completed. Output tokens are 1,734 / 3,662 / 3,472; the job and all five
source records remain partial.

The post retains target kind normative. Post/A/B preferences are non-quantitative;
the factual engine does not verify them. C's claim of a greater-than-2% price rise
has an exactly bound but unresolved `no_schema` execution, no observation or
factual result. C's priority conclusion is skipped, its unspecified inference gate
is unsupported, and reasoning validity is not assessed. D's full conditional
position is retained even though its mention is unmatched and the engine returns
`no_claims`. There is no ERE result or independently verified numerical evidence.

Extraction limits remain extensive: the post has classifier span uncertainty and
an unmatched full normative span, with graph connective/subject/count/coverage/
relation-marker and span warnings. A/B classifiers include a low-confidence
`factual_assertion` label alongside opinion; their actual executions are skipped
and the reports correctly interpret the source text as values. A's graph flags
subject context; B's graph is partial with no listed uncertainty. C retains a
duplicate span/count mismatch and count/end-span uncertainty, with graph missing
connective and relation-marker warnings. D has classifier count/type uncertainty,
an unmatched mention, and a no-claims graph. None of these limits is replaced by
an invented factual assessment in the reports.

**Support:** Preserves the choice between employment and price priorities as a
normative disagreement. It recognizes the substantive purchasing-power objection
and keeps C's numerical assertion unresolved. D's severity criterion is a stated
conditional standard, distinguished from the information needed to apply it.
Neither D's criterion nor the other value positions is labeled a failed fact.

**Oppose:** Grounds the opposing case in B's competing preference while explicitly
separating C's unresolved numerical premise from its normative conclusion and
unassessed inference. Its post/A/D entries preserve the other positions. It uses
"refutes" once for B's expressed stance, but immediately describes a normative
value criterion, not an engine factual verdict. The same valid citation IDs also
appear inline in prose as well as in structured citation arrays; this is redundant
presentation, not a fabricated citation or unsupported evidence.

**Arbiter:** Retains every source and the full normative target, explains both
value priorities, leaves C's numerical premise unresolved, and presents D's
conditional criterion without manufacturing an agreed hierarchy. Unsupported
engine structure is explicitly distinguished from invalid reasoning.

The generated numerical statement is attributed to C, never presented as an
observation. Each factual/status description and cross-source comparison has the
relevant source/check citations. Generic language about clarifying "measure,
dates, or calculation" follows the engine reason; it does not explicitly claim
that C omitted the already supplied months. No material numerical, citation,
authority-transfer, normative-failure or causal-finding defect was found.

## REGRESSION-ERE

Evidence: [browser result](browser-regression-ere-v6-01/result.json),
[worker result](docker-roles-v6-01/7cc157b7a453c225f8c735764edfb35f.json), and
[receipt](docker-roles-v6-01/7cc157b7a453c225f8c735764edfb35f-receipt.json).
Browser result SHA-256:
`6615395401c42308c3f8a310d761131fc7f85a9530b964ef3fe3879eae726975`.
Both original sources survive, all eight stages completed, and all three roles
completed, with 768 / 4,436 / 2,208 output tokens. The opposing output exceeding
4,096 tokens illustrates why the explicitly bounded evaluation setting was raised
after the observed truncation; the per-job cap remained unchanged.

Both source records are partial. The post classifier flags its second end span;
its graph is partial with no listed uncertainty and retains the exact connective
"therefore", an `asserted_inference` link, and `inference_kind=unspecified`.
The two bound descriptive claims are SUPPORTED under their own CPIAUCSL/UNRATE
observations and calculations. A's causal question has no factual analysis or
numerical claim, and its classifier flags stance/question-type uncertainty.

The factual gate passed, assessment is `not_assessed`, and ERE completed with
the same frozen diagnostic identity, sample, predictor removal and limitations
described in the UI example. The source records keep current observation vintage
separate from the persisted reference date. No supplied question is promoted into
a new factual or causal claim.

**Support:** The source-local summary correctly says the post "infers" its
conclusion; its assessment states both checked movements, passed factual gate,
unassessed reasoning and the frozen context's inability to establish causation,
effect direction or submitted-period mechanism. The 0.48% display and
2.2-percentage-point decline come from the cited calculation, without new
arithmetic. Its conclusion explicitly calls the inference unspecified and not
established as causal. However, `summary[0]` says the post argues that the CPI
increase "led to a decline in UNRATE". This **is an actual residual typed-relation
phrasing error**: it attributes a stronger causal link than the recorded unspecified
inference. It is confined to the opening attribution, not a claimed verified
causal finding, and the same report subsequently corrects the scope. The recorded
output remains unchanged; exact relation-typing adherence is not claimed.

**Oppose:** Explicitly preserves the unspecified inference, both supported facts,
and A's uncertain question. It reports CPI not retained in frozen in-sample
selection and does not infer that causality is disproved. Its criticism is that
the observed movements do not establish the inference, not that the factual
values were false. The question is explicitly neither verified nor a failed
factual check. All narrative claims cite their source/check/relationship scope.

**Arbiter:** Retains both source contributions, the whole target, supported facts,
unassessed inference and noncausal diagnostic boundary. It does not repeat the
support opening's "led to" attribution; instead it uses "infers" and states that
one movement has not been shown to cause or logically necessitate the other.
Predictor removal is reported as frozen selection, not causal disproof.

**Severity and disposition:** the support opening is less faithful than the typed
record and remains a real quality issue. Read with the same report's explicit
denial of established causality, the authoritative graph and the other two roles,
it is not a material blocker for a clearly fallible **local preview**. It would
preclude a claim of perfect typed-relation compliance or generally reliable causal
interpretation. No fabricated number, source authority, causal finding, forecast
or ERE result was found. This bounded judgment does not relax the production
contract or mutate model output; it records the observed limitation honestly.
