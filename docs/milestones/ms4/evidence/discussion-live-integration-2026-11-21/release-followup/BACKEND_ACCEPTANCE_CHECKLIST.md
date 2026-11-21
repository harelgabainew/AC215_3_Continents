# Backend report acceptance and bounded continuation

November 21, 2026. This checklist complements the predeclared
[five-case protocol](PROTOCOL.md) and [input-only cases](cases.json). It describes
the candidate change and review criteria before the new paid batch. It does not
claim that those live outputs have already passed.

## Candidate changes

`discussion-grounded-roles-4` keeps the existing report contract and one provider
call per role. It adds source-local writing packets with each source's allowed
citations, own checked-observation citations and stance uncertainty. A source with
no checked observations is explicitly barred from invoking another source's
official corroboration in its contribution summary or assessment. A separate
global checked-citation list supports comparisons that cite both the assertion
and the actual checked claim in the same global narrative.

The provider schema orders contributions before the global summary/conclusion.
The strict server cardinality and citation validators remain intact. Relationship
`assessment_status` is now supplied explicitly alongside its gate and reason.
Concrete writing guidance distinguishes values from failed factual checks,
conditions from missing information needed to apply them, and engine capability
limits from assessed logical validity. ERE remains frozen in-sample statistical
context. No new model call, automatic retry, broad textual rejection expression,
foreign-source citation allowance or factual-verdict override was added.

These changes address observed failures by improving the evidence and writing
instructions before generation. Existing narrow guards still withhold known
unsafe output. Prompt changes alone do not prove model adherence; actual output
review remains necessary.

## Review checklist for each actual terminal job

1. **Identity and completeness.** Compare the saved request with every retained
   source, author, reply identity and whole target. Record job status and each
   role status separately. Preserve classifier uncertainty and source `partial`
   states; a completed worker stage does not imply an accepted role.
2. **Per-source authority.** For each contribution, read its summary and assessment
   against that source's original text, bound statements, execution and factual
   result. A source without its own observed check must not receive official-data
   corroboration, a resolved date or another source's factual verdict.
3. **Global citation support.** Every narrative that compares a reported assertion
   with observed data must cite both the reported source/claim and the actual
   checked claim. A previous paragraph's citation is insufficient. Correct numbers
   alone do not establish correct attribution.
4. **Factual status and numbers.** Supported/refuted findings stay attached to the
   checked source; missing-grounding assertions remain unresolved. Repeated
   original numbers are attributed assertions. Decrease magnitudes and explicitly
   approximate decimals must match the cited recorded calculation; no new
   arithmetic, observation or forecast may be invented.
5. **Values and scope.** Identify preferences, acceptability criteria and
   conditional positions as substantive contributions. Do not call them
   unverified normative facts or failed thresholds. Restrict anecdotes to the
   reported circle/workplace; retain questions/reactions without inventing claims.
   An uncertain stance must not become a confident assignment to a side.
6. **Reasoning and ERE.** An unsupported factual gate means unsupported engine
   structure, not invalid logic. `not_assessed` remains not assessed. Passed facts
   and predictor selection do not establish causation or the submitted-period
   mechanism. Retain the separate frozen ERE record and its limitations.
7. **Role quality.** Supporting/opposing cases acknowledge contrary evidence; the
   arbiter reviews the original full record rather than treating earlier prose as
   evidence. Avoid forced balance, a fabricated winner, or reducing a broader
   conclusion to its numerical premise.

The runnable UI demonstrator must publish all three structurally accepted roles
with no known material defect under these criteria. The four fixed regression
cases must also receive explicit role-by-role review; failures remain in the
reported denominator and require a concrete disposition rather than silent
replacement. Source-level uncertainty can legitimately leave a job `partial`.

The user authorized bounded validation and release. A separately conducted agent
review of the actual outputs can support a scoped release decision when the
declared criteria and operational checks pass. Held-out quality and independent
human acceptance remain unmeasured; those are limitations to report, not an
invented additional approval requirement. Do not label this small authored batch
as representative model accuracy or general semantic correctness.

## Why roles can be unavailable or withheld

Deployment synthesis flags can disable generation explicitly. A model/provider
failure, structural failure, known semantic guard or budget exhaustion yields the
recorded safe status/code rather than accepted narrative. The arbiter requires
both case roles to be completed; a rejected/unavailable case yields
`case_unavailable`. Raising a validation allowance does not enable synthesis or
erase any of these checks, and acceptance must not be simulated by changing a
status or replaying a paid call automatically.

## Explicit five-job validation allowance

[budget-policy.json](budget-policy.json) records the user-authorized purpose,
November 21 UTC date, exact prior counters and finite ceiling. It has **not** been
applied by the backend implementation agent; the live-run owner invokes it.

The original admission ledger starts at 12 jobs, 30 generation calls, 1,197,691
input tokens, 184,955 output tokens, 439 Jev calls and 18 FRED requests. The policy
allows at most five new jobs: **17 total jobs, 45 generation calls, 2,447,691 input
tokens and 348,795 output tokens**. Existing 2,000 Jev and 5,000 FRED daily limits
and all per-job limits remain. The original cumulative Vertex ledger remains
capped at **US$5**; its observed starting accounted amount was **US$0.454416**.
Unknown attempts remain reserved. This is not final billing or a Jev/cloud cost
budget.

The evaluation worker receives:

```text
--worker --allow-live
--budget-ledger /evidence/vertex-validation-budget.sqlite3
--continuation-policy /evidence/release-followup/budget-policy.json
--output /evidence/<new-attempt-directory>
```

Both API and worker must set `DISCUSSION_MAX_DAILY_JOBS=17`; that setting is in
their immutable configuration identity. The original job database must already
exist, and the original USD ledger must be populated and preserve the earlier
generation attempts. The policy installs transactionally only against the exact
saved day, counters and zero-active-job state. It adds an audited definition/hash
and application time without resetting counters. New jobs pin that policy hash.
A normal worker without the explicit policy cannot charge those jobs. A restart
reuses the same ceiling; another policy ID cannot replace it, and changing the
UTC day fails without resetting its counters. A sixth additional admission is
refused. The normal production daily defaults are unchanged, and hosted runtimes
cannot use this local-only injection.

The harness records the applied policy and starting dollar ledger in the run
manifest and `validation-budget-policy.json`. Provider counters and dollar usage
continue to accumulate in the original stores. Any further paid batch requires a
deliberate recorded decision within the remaining authorization and bounds; this
five-case policy does not grant automatic retries or a fresh quota.

## Offline verification

Focused tests cover source-local observation isolation, explicit unassessed
relationship status, contribution-first schema order, unchanged output limits,
exact counter preservation, five-job/full-token ceilings, refusal of a sixth job,
default-worker refusal, wrong-day/stale-counter/hosted rejection, policy immutability
and refusal of fresh/empty USD stores. These tests establish implementation
boundaries, not live report quality. The paid-run owner and reviewing agent must
attach the actual batch results separately.
