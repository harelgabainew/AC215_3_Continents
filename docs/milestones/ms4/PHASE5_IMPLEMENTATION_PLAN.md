# Phase 5 - Clear, evidence-grounded explanations

Plan for Harel's review, November 30, 2026. **No Phase 5 implementation is authorized
by this document.** Harel requested local Phase 4 startup, branch publication/CI,
then planning the next phase. This expands Phase 5 of [the execution plan](MS4_EXECUTION_PLAN.md).
Use the connected Phase 3/4 candidate, preserving its [grounding limitations](PHASE3_GROUNDING_FAILURE_REGISTER.md).

## Outcome and scope

Discussion should show a brief arbiter assessment first, followed by concise
supporting and opposing cases. Each explanation must say what the evidence means,
what remains uncertain, and why; series IDs and exhaustive source inventories
belong in expandable evidence. Claim should have its own two-sentence assessment,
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

## Current code that determines the work

- `services/api/src/antagonist_api/discussion/generation.py` owns the actual agents:
  `evidence_view`, `messages_for`, `ReportText`, `output_schema`,
  `semantic_safeguards`, `generate_role`. Its current prompt is
  `discussion-grounded-roles-6`. Do not revive older agent scaffolds.
- Current output requires 1-3 summary items, one contribution record per source
  (each with summary and assessment), and 1-3 conclusion items. This structural
  repetition helps explain the amount of text; it needs a contract/prompt change.
- Support and oppose already receive the same evidence packet. Arbiter receives
  that packet plus both accepted cases. Preserve this, rather than partitioning
  the evidence by Jev's stance labels or treating role prose as new evidence.
- `discussion-2.0` adds source preparation, unresolved predicates, inferred or
  selected topics, facts-only mode, evidence revisions and receipt reuse. The
  agent packet must explicitly represent these states. It currently centers on
  classifier mentions and bound statement execution; audit omitted/unbound
  preparation information before claiming every failure is understandable.
- `DiscussionResultView.tsx` already renders arbiter first. Keep that ordering;
  change the volume and structure of explanations, not the source-evidence page.
- The enabled Claim path is `PreparationWorkspace.tsx` / `use-preparation.ts`,
  with durable sessions and currently two steps. The legacy path also exists in
  `ArgumentWorkspace.tsx`. Changing only that legacy empty Perspectives screen
  would miss the actual enabled Claim experience.
- Discussion has eight preparation/topic generation calls plus three reserved
  report calls; Claim currently has an eight-call session ceiling. Evidence/focus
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

**Deliverable:** `PHASE5_AGENT_TRACE_REVIEW.md`, with trace pointers and proposed
before/after explanations grounded in those exact facts. This is the first coding
session's concrete task; it can proceed entirely offline once Harel starts Phase 5.

### 5.1b - Make the output and UI reviewable

1. Propose one short primary explanation per role (start with 2-3 sentences), one
   essential limitation when needed, and citation IDs. Keep complete source
   coverage in expandable contribution details; avoid repeating a second global
   conclusion by default. Typed numerical statuses remain visible outside prose.
2. Build a standalone HTML preview with two concrete examples: a useful completed
   discussion and a partial discussion. Show current versus proposed text,
   arbiter-first placement, both cases, details and clickable source/evidence labels.
   Preview text is an editorial illustration, not claimed fresh model output.
3. For an inferred question such as "How did unemployment change?", make the two
   cases describe defensible differing positions about that topic. Do not pretend
   participants support/oppose the literal wording of a question or fabricate a
   winner when the comments have no substantive disagreement. Include that state
   in the preview. Facts-only continues to have no case-generation step.

**Ask Harel at this checkpoint:** Is the length/content informative, and does the
neutral-topic example represent the discussion correctly? Apply his changes before
implementing the new visible report. The earlier Phase 2 preview did not approve
these Perspectives changes.

### 5.1c - Version the report contract and evidence packet

1. Add a versioned compact role shape in the authoritative shared Python contracts.
   Keep readers for stored legacy reports and preserve status/error/model/prompt/
   evidence identity. Export schemas, generated types and browser guards together.
2. Add preparation state/issue categories and target provenance to the agent evidence
   packet without importing raw transport noise. Ensure every output citation maps
   to the correct source, predicate and current factual status.
3. Keep support/oppose evidence identical and freeze its fingerprint. Arbiter can
   inspect only accepted cases tied to that fingerprint, plus the original evidence.
   Inferred topics have no participant author and never fill factual context.
4. Update output schema and prompts together. Validate length/structure/coverage
   and reject malformed output; do not silently truncate prose and lose a caveat.
   Do not add model calls or retries merely to enforce shorter output.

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
   eight-call ceiling (proposed split: at most seven preparation calls plus one
   assessment). Record the allocation at creation; do not retroactively increase
   existing sessions or steal reservations already spent. If remaining capacity
   is unavailable, show the deterministic factual summary and an explicit limit.
5. Extend the local and private HTTP worker/dispatch action types, timeouts and
   fingerprints together. Use an opt-in capability/default-off rollout; avoid an
   API that queues an assessment the worker cannot execute. Do not deploy here.
6. Connect `PreparationWorkspace.tsx`, its session client/guards and navigation.
   Keep the disabled legacy Claim path functional; update its copy or implement
   a compatible adapter only where the agreed feature actually supports it.
7. Keep a deterministic summary for generation unavailable/rejected/disabled states.
   Clearly identify it as a factual summary, not an agent verdict. Facts and gates
   remain authoritative even when generated prose is missing.

**Done when:** a two-sentence assessment cites the current Claim evidence; a changed
answer or failed generation cannot expose stale prose or lose completed checks.

## Order, release checks and boundaries

Implement **5.1a -> preview approval -> 5.1c/d -> 5.2 -> Claim placement approval ->
5.3b -> integrated checks**. Source/evidence authority comes first because it feeds
both agents and Claim. The versioned Discussion shape proves the shared explanation
boundary before adding another durable Claim task. Do not combine this with ERE,
reranker or concurrency changes; each would change the evidence being explained.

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
