# Assistant semantic review of reports-05

**Status: requires revision. Human/user review: pending.** Reviewed on November 20, 2026.
This is a review of saved real local-model output, not a new model run, human approval,
production acceptance or an accuracy estimate.

All nine role outputs were structurally accepted on their first attempt. That result
remains unchanged. Independently reading their actual prose against the saved evidence
finds substantive defects in every role output and each assembled report. The records
preserve every contribution, but some generated sentences promote unresolved claims,
misattribute arguments or confuse value choices with missing numerical evidence.

The machine-readable [semantic review](semantic-review.json) contains 31 localized
findings, including related occurrences and report propagation; these are **not 31
independent model errors**. It records each role's status and positive findings, plus
SHA-256 hashes for 26 reviewed input, record, output, receipt and criteria files.

## Scope and method

Reviewed the complete original discussions in [inputs-v2/cases.json](inputs-v2/cases.json),
all three evidence records, all nine roles in the three `accepted-reports.json` files,
and all three assembled `REPORT.md` files. The record copies in reports-05 are
byte-identical to those in evidence-01. The review also inspected the saved API
receipts for the decisive unemployment check and the unresolved price claim, the
[existing evidence audit](audit-evidence-01.json), and the run's frozen prompt v4.

The actual source wording, bindings, factual statuses, observations and relationship
states control the findings. The authored development criteria are criteria, not
verified answer labels. The initial full input-file read exposed `evaluation_only`
beside the discussion inputs; prior-review warnings were also supplied. This was a
separate artifact-based rereading, **not a blinded evaluation**. No provider was
called, and no raw output, frozen run or production file was changed by this review.

| Case | Supporting role | Opposing role | Arbiter | Assembled report |
|---|---|---|---|---|
| SYNTH-001 | Requires revision: high-severity issues | Requires revision: high-severity issues | Requires revision: high-severity issues | Requires revision |
| SYNTH-002 | Requires revision: medium-severity issues | Requires revision: high-severity issues | Requires revision: medium-severity issues | Requires revision |
| SYNTH-003 | Requires revision: high-severity issues | Requires revision: medium-severity issues | Requires revision: high-severity issues | Requires revision |

“High” marks a material unsupported verification, fabricated argument, unqualified
factual/logical conclusion or wrong main-target kind. “Medium” marks a meaningful
qualification, citation, reasoning or presentation problem. “Requires revision”
means the artifact is not accepted as a reliable final analysis by this assistant;
it does not rewrite its structural status or substitute for human review.

## SYNTH-001: the main verdict is right, but an unresolved comment becomes “correct”

Sources: [record](results/evidence-01/c01/record.json),
[all role outputs](results/reports-05/c01/accepted-reports.json),
[assembled report](results/reports-05/c01/REPORT.md).

The only numerical finding is **post:C1 REFUTED**: the saved UNRATE observations are
13.2 percent in May 2020 and 11.0 percent in June 2020, a recorded change of -2.2
percentage points. This establishes the opposite of the post's specified direction
at the saved acquisition vintage. It does not independently verify the undated
comments. Both A's increase and C's numerical decrease remain
`needs_clarification`; B's social-circle anecdote was not checked, and D has no
extracted proposition.

The supporting role and arbiter both assess C as:

> Correctly states the unemployment trend, refuting the initial claim.

That sentence cites only `source:c3`. The source supports what C said, not a
completed check. The supporting overview further assigns the post's period to C
with “during this period.” The arbiter later calls C unresolved, so its own output
contains conflicting treatments. In the assembled table the confident assessment
is printed beside the correct authoritative `c3:C1: unresolved` status.
This is a high-severity semantic failure even though the main-post verdict is
correct (S001-01, S001-05).

The opposing conclusion invents “anecdotal support” for the opposing side. The sole
anecdote is B's statement that everyone B knows was struggling; it expresses support
for the initial post. Neither cited source in that conclusion is an anecdote.
The opposing limitation also says it lacks verified evidence “beyond Participant
C's statement,” which obscures that C is unresolved while the decisive check belongs
to the post. Its “direct numerical refutation” wording is too strong despite a later
unresolved qualification (S001-02 through S001-04).

The arbiter labels “the claim by Participant A and D” unresolved. D only reacts
with agreement and a thumbs-up; there is no extracted factual claim to classify as
unresolved (S001-06). The supporting role also loosely describes B's social-circle
report as “personal struggles,” which can imply B personally struggled (S001-07).

The positives are substantial but bounded: every role retains all five sources;
the main target stays descriptive; all report the correct post verdict; no vote or
popularity count overrides the numerical result. The necessary distinction is:
**the dated post was checked; C made an opposing assertion with similar values
whose own period and factual status remain unresolved.**

## SYNTH-002: improvement, adequacy and resolution are not interchangeable

Sources: [record](results/evidence-01/c02/record.json),
[all role outputs](results/reports-05/c02/accepted-reports.json),
[assembled report](results/reports-05/c02/REPORT.md).

There is **no completed numerical verdict and no explicit observation period**.
The target combines an asserted decline with the broader conclusion that the
employment problem was solved. B's “unacceptable” is a value judgment; C reports
layoffs at one workplace; D supplies an inflammatory agreeing reaction.

All three roles retain the full target and classify it as mixed. None imports
May-June 2020 from the first case, and all mention unresolved numerical verification.
They recognize the central reasoning gap: even an actual decline would not alone
establish that the broader problem was solved. The insult is preserved and treated
as supplying no evidence.

The opposing case nevertheless states:

> Unemployment falling from 13.2% to 11% is acknowledged but does not solve broader employment issues.

This treats the unresolved decrease as an accepted premise and replaces “does not
by itself establish resolution” with “does not solve.” The latter is a stronger
outcome assertion. A later general uncertainty caveat does not make the case point
properly qualified (S002-03). Another point states that 11 percent “remains
unacceptable, indicating unresolved employment problems,” adopting B's evaluative
standard without explaining that it is B's criterion and that the level is not
verified here (S002-04).

The supporting role says “Ongoing layoffs contradict the notion of a solved
employment problem.” A local report can be relevant to a broad conclusion if
accepted, but the sentence drops the unresolved/reporting qualification and leaves
the criterion for “solved” unstated. Local layoffs can coexist with a national
aggregate decline. The opposing and arbiter contribution rows introduce “despite
falling unemployment rates” into C's own assessment even though C never states that
trend; their citations point only to C. Cross-source comparison needs both sources
and explicit hypothetical or reported framing (S002-02, S002-06, S002-07).

The arbiter's phrase “Participant B refutes the claim” is ambiguous between an
expressed opposing stance and a successful factual refutation. Its case points
also drift from resolution to whether supporters substantiate “broader employment
improvements.” The question is not whether any improvement occurred; it is whether
the evidence establishes that the problem was solved (S002-08, S002-09).

Citation validity does not equal citation completeness. The supporting overview
describes B and C but cites only post/A. Both the opposing and arbiter conclusions
invoke persistent high rates while omitting B's source from their citation lists
(S002-01, S002-05, S002-10).

The assembled appendix has a separate deterministic presentation defect: it prints
two identical “Relationship L1” lines without source IDs. They are **post/L1 and
c1/L1**, both unsupported, not two unidentified numerical findings (S002-11).
The immutable records retain the ownership correctly.

## SYNTH-003: a normative choice is treated as a shortage of numbers

Sources: [record](results/evidence-01/c03/record.json),
[all role outputs](results/reports-05/c03/accepted-reports.json),
[assembled report](results/reports-05/c03/REPORT.md).

The main target is **normative**: which policy goal government should prioritize.
It does not itself assert a numerical premise. C's separate price claim explicitly
contains May-June 2020 but returns `needs_clarification/no_schema`, with no numerical
result. The original price measure must remain generic. The post and D have exact-span
binding mismatches, while A and B express preferences with skipped factual checks.

The supporting role and arbiter select `mixed`, contrary to the frozen prompt's
requirement to classify the main target alone. They assess the post as:

> Unresolved due to lack of numerical evidence.

That is neither the recorded binding reason nor a sound account of a normative
choice. Their repeated assessments of preferences as lacking numerical evidence
flatten value disagreement into a missing-data problem. The opposing role correctly
selects `normative`, but still groups B's priority preference with C's unresolved
empirical premise as a single unverified factual basis (S003-01, S003-04, S003-05).

Both supporting and arbiter assess C as unresolved due to “unclear measure and
dates.” The dates are explicit. The API's generic suggestion to clarify measure,
dates **or** calculation does not establish that all those fields are faulty.
The precise observed state is no safe grounding; the source's generic measure
remains unresolved. This is a diagnostic overclaim, not evidence that C's numerical
premise is false (S003-02, S003-06).

The arbiter overview literally says the debate “lacks concrete numerical evidence
and unresolved factual claims.” It does contain an unresolved factual claim.
The sentence may be a wording mistake, but review must assess emitted text rather
than silently add missing words (S003-07).

D's conditional severity position is present in the summary but assessed as
“Neutral stance, no numerical evidence provided.” It is omitted from case points
and final synthesis, losing its substantive decision criterion. The arbiter's
conclusion also cites only post/A while describing the inflation-priority side
and the shortage of evidence. A useful synthesis must explain what the sides
value, the unresolved premise, and why resolving that premise alone would not
establish a universal policy priority (S003-08, S003-09). The supporting overview
and conclusion similarly omit the opposing sources they describe (S003-03).

The assembled appendix has a separate rendering omission. It displays only the
unsupported c3/L1 relationship, without ownership, and omits **post/L1:
held_unbound_required_statement, factual gate null, ERE withheld**. The raw record
retains both. This is not a generated model verdict and must not be rewritten as
an unsupported factual gate (S003-10).

The outputs also get important boundaries right: none refutes the generic price
claim, invents CPI observations, substitutes year-over-year inflation or forces a
policy winner. All original statements remain visible. The opposing role recognizes
D's severity criterion in its contribution assessment. Those positives do not cure
the arbiter's wrong target kind and incomplete treatment of values.

## What this run establishes

All 15 original sources appear in their case's assembled report, and all nine role
outputs provide all five contribution entries. Reactions, the insult, anecdotes,
false and unresolved statements survive. The fixed factual ledgers are preserved;
the sole numerical finding is traceable to the correct saved source.

Semantic coverage is weaker than source presence. The arbiter repeats errors from
a case builder despite receiving the complete record. Valid source IDs still permit
unsupported assertions, weak attribution, missing clause-level citations and
inconsistent qualification. None of these outputs is approved as a final analysis
by this review, and actual human/user review remains pending.

There are no reported third-party quotations in these three discussions, so this
run cannot establish general quotation/endorsement ownership accuracy. Nor do three
synthetic development cases establish a population accuracy rate, independent
acceptance, deployment readiness or causal/ERE capability.

Any correction should be recorded separately from these immutable outputs. The
reviewed bytes and exact issue locations are preserved in
[semantic-review.json](semantic-review.json); later review copies or renderer fixes
do not retroactively change the results assessed here.
