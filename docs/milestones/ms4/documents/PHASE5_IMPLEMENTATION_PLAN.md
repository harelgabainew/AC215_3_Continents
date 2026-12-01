# Phase 5 - Evidence-grounded cases and arbiter assessment

**Latest decision:** Harel selected **A ? Finding first** after reviewing the
three alternatives. The selected layout and cited-headline content structure are
implemented locally. See [Option A implementation and validation](PHASE5_OPTION_A_IMPLEMENTATION.md).
The earlier rejection and alternatives remain historical evidence; product review
of this implementation is still Harel's decision.

**December 1 execution authorization:** Harel subsequently instructed implementation
and testing end to end, including regression fixes. This supersedes the earlier
plan-only/stop-for-preview checkpoints below. The proposed third Claim Assessment
step and case/arbiter structure are implemented for his later review; a labelled
[HTML artifact](../PHASE5_REPORT_PREVIEW.html) remains available. See the
[agent trace review](PHASE5_AGENT_TRACE_REVIEW.md) and [implementation report](PHASE5_IMPLEMENTATION_REPORT.md). Earlier proposal text records
the intended scope and decision history, not a renewed approval requirement.

Plan for Harel's review, November 30, 2026. **No Phase 5 implementation is authorized
by this document.** Harel requested local Phase 4 startup, branch publication/CI,
then planning the next phase. This expands Phase 5 of [the execution plan](MS4_EXECUTION_PLAN.md).
Use the connected Phase 3/4 candidate, preserving its [grounding limitations](PHASE3_GROUNDING_FAILURE_REGISTER.md).

**December 1 revision requested by Harel:** organize each side's comments into a
case, including inflammatory comments and opinions; supply their actual factual
checks and relationship/statistical results; then have the arbiter summarize and
assess both cases. This revises the plan, not the application. The detailed output
shape and counting rules below are proposals for his review. Implementation,
publication and additional paid validation are not authorized by this revision.
The [Single Claim recovery follow-up](SINGLE_CLAIM_RECOVERY_IMPLEMENTATION.md) and
[Discussion flow correction](PHASE34_EVIDENCE_FIRST_IMPLEMENTATION.md) are the
current local input/evidence baseline; do not restore the pre-analysis review gate.

## Outcome and scope

Discussion should show an arbiter assessment first, followed by supporting and
opposing cases built from the participants' actual positions. Each case explains
its main talking points, which factual premises held up, which failed or remain
unresolved, what relationship checks actually establish, and how much opinion or
inflammatory language appears. Compact computed summaries accompany the prose;
the agents do not calculate their own percentages. Series IDs and exhaustive
source inventories belong in expandable evidence. Claim retains its separate two-sentence assessment,
without inventing two opposing people. Neither output can change factual results.

Start by inspecting the actual agent inputs, prompts and outputs. Then approve a
concrete presentation, version the contract, implement generation and its lifecycle,
and finally connect the UI. Changing only CSS or truncating existing prose would
hide repetition without addressing the reason it is produced.

Keep ERE/reranker repairs in Phase 6 and parallel execution in Phase 7. Do not
expand grounding recovery, add an automatic critic, invent correlation/causality,
or enable new cloud flags as part of this phase. All validation remains offline
unless Harel later approves a specific live batch. CI success does not accept
model meaning, grounding quality or deployed provider behavior.

## Agreed direction and proposed interpretation

The classification has independent dimensions: **stance toward the target**,
**content type**, and **inflammatory language**. A comment can oppose the target,
contain both facts and opinion, and be inflammatory. It still belongs in the
opposing case. Inflammatory wording neither removes its factual evidence nor
makes its statements false. Jev's classification is an interpretation, separate
from deterministic factual verdicts.

The workflow to implement is:

1. Preserve the supplied main statement, or the labelled topic inferred from the
   comments when there is no main post. Retain target provenance and uncertainties.
2. Classify sources and attributed statements; verify each source using the
   existing pipeline and optional post-evidence recovery. Preserve failed checks.
3. Freeze one current evidence revision after the user continues from evidence.
   Build source-owned case membership and deterministic summaries from it.
4. The supporting agent builds the supporting case; the opposing agent builds
   the opposing case. Both have the same authoritative evidence available, with
   different explicit primary-source assignments. The opposite side's evidence
   is counterevidence, not material to attribute to their own participants.
5. The arbiter receives both accepted cases **and** the original evidence and
   computed summaries. It checks the cases against that evidence and explains the
   comparison. Generated cases never become factual evidence themselves.

**Proposed arbiter output:** paragraph one summarizes the positions and evidence
coverage of both sides; paragraph two assesses what the evidence supports, where
the reasoning remains uncertain and what the disagreement depends on. This is
the proposed completion of Harel's unfinished description of the second paragraph,
not an attributed approval. No forced winner, false balance or credibility score
based on inflammatory wording. Confirm it with concrete examples at 5.1b.

### Membership and attribution rules to make explicit

- `supports` and `refutes` identify expressed stance, not whether an argument is
  true. A factually refuted supporting comment remains a supporting comment whose
  premise failed; it does not automatically become an opposing participant.
- Inflammatory, opinion, question and reaction labels do not exclude a source.
  Every source appears in the coverage ledger, even when it has no factual checks.
- For `mixed`, use supported source/span attribution to assign the relevant points
  to each case, labelled as a mixed contribution. Do not invent a split if Jev did
  not provide enough information. A source can inform both cases without counting
  as two submitted comments or two independent factual receipts.
- `neutral`, `unclear`, irrelevant and classification-unavailable sources remain
  visible in shared context and in the arbiter's coverage summary. Do not force
  them into a side. Separate relevant-but-uncertain from explicitly irrelevant.
- A neutral inferred question is not itself a proposition to refute. Use only
  positions actually expressed in the comments. If there is no identifiable
  opposition, show that state rather than manufacture an opposing case. Facts-only
  mode continues to skip case generation.
- Report original-post evidence separately from comment totals. A selected comment
  used as the target remains the same source, not a second synthetic contribution.
  Reply-local disagreement must not be mistaken for opposition to the main target.

### Quantities: compute them before prompting

Implement a typed summary builder. Every quantity records its unit, numerator,
denominator, source/check/link IDs, exclusions and frozen evidence/target identity.
Use counts first for the current small discussions; percentages are optional and
always show the denominator. Never display a percentage when its denominator is zero.

| Quantity | Proposed counting rule |
| --- | --- |
| Stance distribution | Count distinct submitted comments in supports/refutes/mixed/neutral/unclear/unavailable buckets. Main-post checks have their own row. Bucket assignment is descriptive, not a vote on truth. |
| Inflammatory language by side | Count flagged comments within that stance bucket; show true/false/unknown separately. Unknown is not clean language. If a percentage uses assessed comments only, label that denominator and the unknown count. |
| Opinions/content types | Count comments with each observed type. Types overlap; percentages need not add to 100%. Missing classification is not absence of opinion. |
| Factual checking | Count unique source-owned factual checks as supported/refuted/insufficient-evidence/unexecuted, with unresolved reasons separated. If showing a success percentage, state whether the denominator is all factual checks or completed supported/refuted checks. Default: show all categories as counts. |
| Comments containing a failed fact | Optional separate count of comments with at least one refuted subclaim. Never call this the percentage of comments that are wholly false. |
| Relationships | Count asserted links, factual-gate outcomes, eligibility and statistical test availability separately. A passed gate is not a valid inference or a causal finding. |
| Statistical results | Include only actual recorded estimates with their metric, window, transformation, method and limitations. Show tested/untested counts. A model coefficient, selected predictor and correlation coefficient are different quantities. |

Deduplicate by source/check identity and evidence revision, not by identical text:
two people making the same assertion remain two contributions, but repeated display
or reuse of one receipt must not multiply it. Discussion-wide totals reconcile to
the source ledger. Mixed-side appearances are labelled overlaps and cannot be summed
to recover the total. Do not invent checks for opinions, skipped reactions or an
extraction failure with an unknown number of factual statements.

ERE unavailability, profile ineligibility, withheld attribution and an inconclusive
test are distinct from a tested absence of association. Phase 5 passes through the
recorded statistical evidence; it does not add correlation estimation or choose a
new significance threshold. If the packet lacks a requested metric, show that
limitation and retain the engine work in Phase 6. A fraction of links with available
statistical context is **coverage**, not a fraction of the discussion proven correct.

### Proposed case and arbiter structure

| Report | Primary readable output | Expandable supporting detail |
| --- | --- | --- |
| Supporting case | Main position and talking points; strongest supported premises; failed/unresolved premises and counterevidence; a compact computed coverage row | Assigned comments and mixed points, original wording, content/tone labels, source-owned subclaim results, gates/statistical results and citations |
| Opposing case | Same structure for objections actually present; distinguish an expressed objection from a successful factual refutation | Same detail structure, restricted to its own assigned contributions; separately labelled counterevidence references |
| Arbiter | Two short paragraphs: comparison, then evidence-based assessment and limits; shared computed coverage/tone summary | Disputed/common points, evidence references, limitations, and any case assertion rejected by comparison with original evidence |

Start with 2-3 sentences per case plus the computed row, and two short paragraphs
for the arbiter. Do not force a complex case into a word limit that removes its
meaning; choose the final visible length in the preview. Full coverage lives in a
shared ledger/source details, not three repetitions of every participant's prose.

**Illustrative counting example, not an experiment result:** one main post plus
four comments fits the current five-source limit. Two comments support it (one
flagged inflammatory), one opposes it, and one has unclear stance. Suppose the two
supporters contain three factual checks: two supported and one refuted. Their case
can say "Two supporting comments; two of three factual checks supported, one
refuted; one of the two comments flagged inflammatory." It cannot say "one third
of supporters are wrong." Suppose the opponent has one supported and one unresolved
check: neither the agent nor arbiter may silently drop the unresolved check. If a
relationship is untested, report "not tested", never "no correlation". The arbiter
compares the substance of the positions, not which side has more comments.

## Current code that determines the work

- `services/api/src/antagonist_api/discussion/generation.py` owns the actual agents:
  `evidence_view`, `messages_for`, `ReportText`, `output_schema`,
  `semantic_safeguards`, `generate_role`. Its current prompt is
  `discussion-grounded-roles-6`. Do not revive older agent scaffolds.
- Current output requires 1-3 summary items, one contribution record per source
  (each with summary and assessment), and 1-3 conclusion items. This structural
  repetition helps explain the amount of text; it needs a contract/prompt change.
- Support and oppose already receive the same evidence packet. Arbiter receives
  that packet plus both case records; audit the acceptance gate before generation.
  Add explicit role-specific primary membership while retaining the common evidence
  as context/counterevidence. Replace the requirement that both cases write a
  contribution narrative for every source; preserve total coverage in the ledger.
- `DiscussionClassification` already separates `stance`, `content_types` and
  nullable `inflammatory_present`; `DiscussionMention` carries stance, ownership,
  endorsement and binding. `evidence_view` includes those classifications, bound
  numerical receipts and relationship/ERE context, but its unbound-statements list
  does not supply the same complete receipt view. Trace every omitted/withheld check
  before changing attribution guards; missing bindings must not be bypassed.
- `discussion-2.0` adds source preparation, unresolved predicates, inferred or
  selected topics, facts-only mode, evidence revisions and receipt reuse. The
  agent packet must explicitly represent these states. It currently centers on
  classifier mentions and bound statement execution; audit omitted/unbound
  preparation information before claiming every failure is understandable.
- `DiscussionResultView.tsx` already renders arbiter first. Keep that ordering;
  change the volume and structure of explanations, not the source-evidence page.
- The enabled Claim path is `PreparationWorkspace.tsx` -> `ClaimRecoveryWorkspace.tsx`
  / `use-preparation.ts`, with durable initial analysis, optional one-round recovery
  and currently two steps. The legacy path also exists in
  `ArgumentWorkspace.tsx`. Changing only that legacy empty Perspectives screen
  would miss the actual enabled Claim experience.
- Discussion has eight preparation/topic generation calls plus three reserved
  report calls; Claim has an eight-generation-call ceiling plus separate Jev-call
  limits (256 in the new evidence-first session, 32 in historical sessions). Evidence/focus
  edits do not reset usage. New explanation work must be budgeted explicitly.

## 5.1 - Inspect, preview and implement the Discussion report

### 5.1a - Trace the current agents before editing them

1. Freeze a small diagnostic set from existing receipts and controlled Phase 4
   snapshots: supported compound, mixed true/false premises, partial clarification,
   unsupported calculation, quoted/rejected assertion, normative disagreement,
   uncertain stance, no-main-post topic and unavailable ERE.
2. Save a readable trace per example: original sources, current topic and whether
   it was inferred, prepared interpretation, factual receipts/gates, the exact
   evidence packet, role instructions, output schema, accepted/rejected output
   and rejection reasons. Label historical model outputs separately from new
   controlled outputs; do not run a paid regeneration for this audit.
3. Build an authority table: asserted text is not verified evidence; a ready check
   is not a completed check; unknown/unsupported/provider error are distinct;
   quotations need correct ownership; ERE is only the supplied statistical context.
4. Identify redundant prompt/output requirements and missing preparation context.
   Keep useful constraints, particularly source-local citations and no borrowed
   corroboration. Record specific examples where current guards miss a semantic
   error instead of treating accepted JSON as a correct explanation.
5. Trace inflammatory supporters/opponents, mixed and uncertain sources, an opinion
   with a verified factual premise, reply-local disagreement, and split recovery
   receipts. Verify which actual checks/ERE fields reach each prompt and why any
   withheld item is withheld. Include numerical observations/calculations, factual
   gates, statistical method/window/results and explicit unavailable reasons.
6. Specify and implement the deterministic membership/summary builder and its
   offline invariants before changing prompts. Reconcile every supplied source,
   check and link; freeze summary identity with the evidence and target. Confirm
   Jev's schema supports each proposed grouping; do not ask a report agent to
   silently reclassify missing stance or manufacture a metric.

**Deliverable:** `PHASE5_AGENT_TRACE_REVIEW.md`, with trace pointers and proposed
before/after explanations grounded in those exact facts, plus a tested coverage
ledger and counting specification. This is the first coding
session's concrete task; it can proceed entirely offline once Harel starts Phase 5.

### 5.1b - Make the output and UI reviewable

1. Preview the case/arbiter structures above: side-specific cases, compact computed
   rows, and the arbiter's comparison paragraph followed by its assessment paragraph.
   Keep complete source coverage in expandable details and typed statuses outside
   prose. Inflammatory comments remain included and visibly labelled on their side.
2. Build a standalone HTML preview with two concrete examples: a useful completed
   discussion and a partial discussion. Show current versus proposed text,
   arbiter-first placement, both cases, details and clickable source/evidence labels.
   Preview text is an editorial illustration, not claimed fresh model output.
3. For an inferred question such as "How did unemployment change?", make the two
   cases describe defensible differing positions about that topic. Do not pretend
   participants support/oppose the literal wording of a question or fabricate a
   winner when the comments have no substantive disagreement. Include that state
   in the preview. Facts-only continues to have no case-generation step.
4. Include the illustrative denominator example, an unknown inflammatory label,
   an untested relationship, and a mixed contribution. Show the original comments,
   computed quantities and proposed prose together so the counts are reviewable.

**Ask Harel at this checkpoint:** Is the length/content informative, and does the
neutral-topic example represent the discussion correctly? Confirm the two-paragraph
arbiter structure and the proposed mixed/unknown/counting rules here, using those
examples instead of a separate long decision questionnaire. Apply his changes before
implementing the new visible report. The earlier Phase 2 preview did not approve
these Perspectives changes.

### 5.1c - Version the report contract and evidence packet

1. Add versioned case and arbiter shapes in the authoritative shared Python contracts,
   plus typed membership/summary records. Keep computed metrics outside model-owned
   prose; model references must resolve to those records and cannot change them.
   Keep readers for stored legacy reports and preserve status/error/model/prompt/
   evidence identity. Export schemas, generated types and browser guards together.
2. Add preparation state/issue categories and target provenance to the agent evidence
   packet without importing raw transport noise. Ensure every output citation maps
   to the correct source, predicate and current factual status.
3. Keep the authoritative support/oppose evidence identical, but give each explicit
   primary-source/point IDs and separately labelled counterevidence IDs. Freeze its
   fingerprint together with target, grouping rules and metric version. Arbiter can
   inspect only accepted cases tied to that fingerprint, plus the original evidence.
   Inferred topics have no participant author and never fill factual context.
4. Update output schema and prompts together. Validate length/structure/coverage
   and reject malformed output; do not silently truncate prose and lose a caveat.
   Do not add model calls or retries merely to enforce shorter output.
   Validate any narrative quantity against its referenced computed metric, including
   its unit and denominator. Reject unsupported percentages or a check count phrased
   as a count of people; display the authoritative computed row even if prose fails.
5. Make the prompt authority explicit: classification determines expressed stance;
   deterministic checks determine factual status; gates do not establish reasoning;
   only recorded statistics support statistical language. Instruct case agents to
   acknowledge their own side's failed premises and inflammatory/opinion content.
   Instruct the arbiter to verify generated case claims against the original packet,
   not to average their conclusions or count repeated allegations as corroboration.

**Done when:** controlled old/new report roundtrips pass, bad citations and stale
versions are rejected, and the packet explicitly distinguishes all required states.

### 5.1d - Connect generation, persistence and rendering

1. Generate the new shape through the existing bounded transport and durable
   Discussion stage machinery. Store the report version, model/prompt version,
   usage and frozen evidence identity with each accepted result.
2. Keep failures honest: rejected/unavailable cases stay unavailable; arbiter cannot
   compare a missing case. Show retained factual evidence without generic invented
   case text. Changed context/focus clears stale prose before any replacement call.
3. Update `DiscussionResultView.tsx` to render the approved compact report, source
   details and meaningful citation labels. Legacy records retain their reader.
4. Test desktop/mobile, refresh, partial results, exhausted role allowance and
   focus/answer changes. Preserve original comments and the existing evidence page.
5. Start roles only on the current stable post-evidence revision (after continuing
   without recovery or after recovery finishes/fails). Recovery, classification or
   target changes invalidate membership, counts, both cases and arbiter together.
   Do not add a new input review screen or require a successful retry to proceed.

**Acceptance:** concise reports and complete details come from the same validated
contract. A failed or exhausted generation step cannot erase a factual receipt.

## 5.2 - Test meaning and authority before calling the new agents ready

1. Extend tests around the actual packet and output validation. Include negation
   reversal, swapped authors, quoted/rejected assertions, identical numbers from
   unrelated sources, unsupported causality, uncertain stance, missing context,
   unsupported operation, provider failure, range ties and unresolved-to-verified
   upgrades. Preserve the audit's accepted negation-reversal example as a known
   guard limitation until specifically addressed.
2. Render quantities and factual status from typed evidence where possible. Test
   that an opinion/emoji is not called a false numerical claim and a failed premise
   is not presented as proof of the opposite causal claim.
   Add denominator/overlap tests: a comment with both supported and refuted checks,
   mixed stance shown on both sides, opinion plus facts, unknown tone, zero checks,
   zero eligible relationships, duplicate receipts and source-local reuse. Assert
   exact counts and provenance, not only schema validity. Test that inflammatory
   supporters/opponents reach their assigned cases and are never discarded or
   treated as factually wrong because of tone.
   Test that untested is not zero correlation; available ERE is not causal proof;
   an outnumbered side is not automatically weaker; and no-opposition discussions
   do not produce invented disagreement. Recovered unbound statements retain an
   explicit coverage gap rather than borrowing another source's factual authority.
3. Test failed support/oppose, absent arbiter, cancellation, duplicate delivery,
   stale revision, role-budget exhaustion and refresh. Assertions must inspect
   preserved receipt identities and absence of stale prose, not just HTTP 200.
4. Review original sources and output side by side. Automated citation/numeric
   checks detect some errors; they cannot establish semantic correctness. Document
   unresolved errors and block affected report activation when they are critical.
5. If live evaluation is later requested, first specify exact cases, provider/model,
   sessions/call/token ceilings, spend accounting and stopping rules, then obtain
   the required new allowance. Do not reuse the exhausted Phase 3 batch, the deferred
   Phase 4 batch or CI credentials as permission. Keep a small reserved comparison
   set separate from prompt-tuning examples; report attempts and skips.

**Deliverable:** a scenario/result table with exact evidence/report versions and
failure reasons. Offline completion is distinct from real-output acceptance;
Harel reviews the readable examples before promotion.

## 5.3 - Give Claim its own short assessment

### 5.3a - Approve placement using real evidence

Show the same completed and partial Claim result in two HTML arrangements:
(1) a third step named **Assessment**, and (2) a short assessment above evidence.
Recommend the third step so evidence stays inspectable and prose has a clear role.

**Ask Harel here:** Which placement should we implement? Do not rename an empty
page before there is a meaningful candidate to review.

### 5.3b - Add a real Claim assessment lifecycle

1. Define a shared, versioned assessment envelope with a two-sentence explanation,
   citations, limits, status and provenance. Its input is the original Claim,
   reviewed interpretations, current receipts/gates and recorded ERE limitations.
   Never wrap Claim in a fabricated multi-person Discussion to reuse the agents.
2. Reuse the validated evidence/transport helpers, while keeping Claim's public
   routes, owner checks, durable state and worker namespace separate. Propose an
   explicit idempotent assessment action on a stable evidence revision, requested
   when the user opens Assessment; duplicate navigation must not spend twice.
3. Bind the assessment to the exact current evidence fingerprint. A changed answer,
   recalculation or retry clears stale prose. Unchanged factual receipts may stay,
   but prose must be regenerated only under the remaining authorized allowance.
4. Reserve at most one assessment call within a fresh Claim session's existing
   eight-generation-call ceiling (proposed split: at most seven preparation calls plus one
   assessment). Record the allocation at creation; do not retroactively increase
   existing sessions or steal reservations already spent. If remaining capacity
   is unavailable, show the deterministic factual summary and an explicit limit.
5. Extend the local and private HTTP worker/dispatch action types, timeouts and
   fingerprints together. Use an opt-in capability/default-off rollout; avoid an
   API that queues an assessment the worker cannot execute. Do not deploy here.
6. Connect `PreparationWorkspace.tsx` / `ClaimRecoveryWorkspace.tsx`, their session
   client/guards and navigation. Use the frozen authoritative analysis plus safely
   attributed recovery evidence, not only `session.preparation`. Initial completed
   claims may have no preparation proposal; split recovered results must preserve
   their separate attribution. Optional assessment must not delay initial evidence.
   Keep the disabled legacy Claim path functional; update its copy or implement
   a compatible adapter only where the agreed feature actually supports it.
7. Keep a deterministic summary for generation unavailable/rejected/disabled states.
   Clearly identify it as a factual summary, not an agent verdict. Facts and gates
   remain authoritative even when generated prose is missing.

**Done when:** a two-sentence assessment cites the current Claim evidence; a changed
answer or failed generation cannot expose stale prose or lose completed checks.

## Order, release checks and boundaries

Implement **5.1a trace + tested membership/counting -> preview approval -> 5.1c/d ->
5.2 -> Claim placement approval ->
5.3b -> integrated checks**. Source/evidence authority comes first because it feeds
both agents and Claim. The versioned Discussion shape proves the shared explanation
boundary before adding another durable Claim task. Do not combine this with ERE,
reranker or concurrency changes; each would change the evidence being explained.

The order matters: first know what evidence actually exists; then establish who
belongs to each case and compute honest counts; then approve the readable output;
then update contracts/prompts and their durable lifecycle together. Otherwise a
polished narrative could conceal missing checks, misassigned comments or fabricated
statistics. If required input is absent, record the gap and its downstream impact
before deciding whether a bounded Phase 5 repair or later engine work is needed.

For each increment run affected contract/backend/frontend tests, then browser and
infrastructure tests when their boundaries change. Before publication run the full
branch CI, actual runtime builds and schema/manifest checks. Drain or pin active
work before changing a runtime fingerprint, keep compatible old readers and retain
usage/evidence during rollback. Never reset a budget or lower grounding thresholds
just to make a report demonstration pass.

**Handoff examples:** completed discussion, partial discussion, no-main-post topic,
failed-case fallback, supported Claim, false-premise Claim and clarified Claim with
retained independent evidence. Show exact facts, text, citations and invalidation.
Publication, cloud activation and live semantic acceptance remain separate decisions.
