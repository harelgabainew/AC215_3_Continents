# Phase 3/4 UI and navigation regression diagnosis

November 30, 2026. Diagnosis requested by Harel after reviewing the running local
app. **No application changes, rollback, deployment or new inference were performed
for this diagnosis.** Earlier uncommitted local-limit changes remain untouched.

## Conclusion

The complaint is confirmed. Phase 3 introduced a parallel Claim UI instead of
connecting preparation to the approved Phase 2 evidence presentation. Phase 4
also made Discussion's preparation gate override the selected navigation tab.
System failures are presented on a clarification screen even when there is no
question the user can answer. This is an implementation regression, not a need
to redesign the product or discard the durable backend work.

The working-branch change is visible between `26f6b89` (Phase 2/paste) and
`210ff44` (combined Phase 3/4 publication). `ArgumentWorkspace.tsx` remains
available; the new capability branch in `Workspace.tsx` bypasses it whenever
Claim preparation is enabled.

## Exact running examples

**Claim session `1ed69efe585d50b99cdbca003a70237f`:**
"Personal consumption expenditures fell by more than 10 percent from March 2020
to April 2020; therefore, industrial production fell from March 2020 to April 2020."

- Saved state: `partial_evidence`, execution finished, one retained receipt,
  **zero clarification questions**, no session-level error.
- C1 is SUPPORTED: PCE 13812.8 to 12249.2; decline approximately 11.32 percent.
- C2 is blocked by `interpretation_failure / review_operation`. This is a system
  interpretation failure, not a demonstrated missing date/measure from the user.
- The UI restores to input. Clicking **View available evidence** reveals the saved
  numerical result in the new simplified view; refreshing returns to input again.

**Discussion `13372a355712393b2d4b9372d6b33a93`:** Harel's CPIAUCSL/UNRATE main post
and four comments, including the employment opinion and causality question.

- Saved state: `waiting`, `preparation_approved=false`. All five classify/prepare
  pairs finished; verification/assembly/roles have not started.
- Main post: one ready predicate; the second has metric-review/retrieval failures.
- Participant A: generic `provider_unavailable / preparation_provider_stopped`,
  no predicates/questions. A recorded generation call returned 8,178 output tokens;
  the durable result does not retain the underlying exception, so it does not
  prove a Google permission error or identify the exact provider failure.
- Participant B: `invalid_numerical_plan`, a system calculation-plan failure.
- Participants C/D: `not_verifiable`, rather than numerical claims proven false.
- **None of these preparations asks a clarification question.** Nevertheless the
  heading says "A little context before we check the facts."
- The enabled **Claims & evidence** tab can be clicked but leaves the same input
  screen visible. **Review available evidence** is a separate execution action;
  it was not clicked during this read-only reproduction.
- This job has used its eight preparation/topic generation calls. This is the
  retained per-discussion bound, separate from the removed local daily caps. Do
  not attribute Participant A's earlier failure to this final count alone.

## Confirmed defects and code paths

| Defect | Evidence | User effect |
| --- | --- | --- |
| Approved Claim view bypassed | `features/workspace/Workspace.tsx` chooses `PreparationWorkspace` before `LiveWorkspace`; the new component implements its own evidence cards, tables and relationships | Phase 2 cards, badges, organized drawer and detailed relationship view are replaced |
| Claim does not advance after execution | `PreparationWorkspace` initializes `view='input'`; execute only calls the hook; only another button sets evidence view | An already-completed partial result still looks like input failure |
| Refresh loses evidence location | View is local component state; session identity/result are restored but view is not derived/restored | Reopening a completed result returns to input |
| Zero receipts prohibit all result review | `hasEvidence = evidence.length > 0`; step 2 is disabled otherwise | All-blocked/not-verifiable/failed outcomes cannot be inspected in the evidence workflow |
| Discussion tab cannot override preparation gate | `preparing` depends on `!preparation_approved || reviewQuestions`; tab click only updates `view` | Enabled evidence/perspectives tabs can appear to do nothing |
| System failure mislabeled as clarification | `DiscussionPreparation` uses the same context heading for every waiting job, regardless of questions | User is asked for context without an actionable question |
| Preparation list lacks approved visual structure | Discussion renders plain `article.panel`; global `.panel` only sets background/min-width, with no dedicated preparation card layout | Contributions, raw statuses, notices and buttons run together |
| Failure details are insufficient | Preparation catches several provider/budget exceptions and stores one generic message | User and operator cannot distinguish malformed generation, timeout, provider availability and authorization from the displayed message |

Claim's partial screen is not a total data loss: its receipt is still saved and
reachable through the extra button. Discussion's top-tab failure is a genuine
navigation dead end until the separate execution/review action is taken. These
are distinct problems and should not be described as every failure blocking all work.

## Browser reproduction and visual evidence

Inspected the actual running frontend with a fresh headless Chrome context using
the saved session IDs above. Existing APIs were read with GET only. Mutating
requests were blocked; none was attempted. The provider readiness probe was
stubbed to avoid fresh inference. This reproduces the UI against real saved
results, not the original user's browser tab or a new model run.

Local captures (ignored artifacts; available in this checkout):

- [Claim returned to input](../../../../artifacts/ui-flow-diagnosis/claim-partial-input.png)
- [Saved Claim evidence in the replacement view](../../../../artifacts/ui-flow-diagnosis/claim-partial-evidence.png)
- [All-blocked Claim with evidence tab disabled](../../../../artifacts/ui-flow-diagnosis/claim-blocked-no-evidence.png)
- [Discussion waiting screen](../../../../artifacts/ui-flow-diagnosis/discussion-waiting.png)
- [Discussion after clicking the enabled evidence tab](../../../../artifacts/ui-flow-diagnosis/discussion-evidence-tab-no-effect.png)
- [Machine-readable observations](../../../../artifacts/ui-flow-diagnosis/observations.json)

Compared against the preserved [Phase 2 partial-result screenshot](../evidence/phase2-2026-11-30/screenshots/partial-desktop.png).
Its input is different, so this is a presentation comparison, not a numerical
before/after experiment. The earlier design already displays verified and
unresolved statements together, with recognizable cards and evidence inspection.

## Why passing tests did not establish this flow was acceptable

`tests/e2e/preparation.spec.mjs` explicitly clicks **Review available evidence**
and then **View available evidence**, accepting the extra navigation instead of
checking that execution leads to evidence. It does not compare the replacement
view to the approved Phase 2 layout. Its screenshot is a capture, not a visual
baseline assertion. The Discussion preparation test exercises the bottom action,
not the enabled top tab while waiting. It misses the zero-question/system-failure
screen Harel encountered. These checks proved narrower behavior than the claimed
product readiness.

## Recommended repair, in order

1. Preserve the backend sessions, receipts, budgets, clarification and selective
   reuse. Do not reset or roll back the whole system to repair presentation.
2. Restore the approved Claim/Discussion evidence components as the presentation
   target. Adapt authoritative preparation/session results into their view data;
   retain blocked/error/nonfactual states without inventing numerical receipts or
   sending the text through the legacy pipeline again.
3. Separate user clarification from system failures. Only genuine answerable
   questions belong in the input conversation. Show failed/unavailable/unsupported
   work alongside successful results, even when no numerical receipt exists.
4. Make navigation and execution distinct. A result tab must navigate or clearly
   explain why it cannot; it must never silently remain on input. One explicit
   partial-review action can start available checks, then lead to evidence without
   a second button. Preserve usable evidence while questions remain optional.
5. Restore the current result screen on refresh and after execution. Returning to
   clarification must not trap the user or erase their route back to evidence.
6. Reuse the approved spacing, cards, status badges and drawers for preparation
   details; remove raw internal-state labels from the primary user flow.
7. Test these exact saved cases plus all-failed, no-question, zero-evidence,
   cancelled, restored and changed-answer states. Assert navigation, preserved
   receipts and the approved visual baseline on desktop/mobile. Keep grounding
   correctness and provider diagnostics as explicit separate acceptance checks.

This is a proposed focused restoration. No repair or rollback was applied during
the diagnosis, and no Phase 5 redesign is needed to address these regressions.
