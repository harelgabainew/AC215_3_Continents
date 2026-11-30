# MS4 execution plan

**Branch publication update — November 30:** Harel explicitly requested publishing
the completed Phase 2 and Discussion paste increment to `feat/ms4-frontend-cleanup`.
The branch change set includes implementation, tests, approved previews and dated
validation evidence. Local-only statements in the implementation records describe
their original checkpoints. Phase 3 remains unstarted; cloud deployment is separate.

**Working checklist · November 30, 2026 · Phases 0–1 complete; Harel reviewed Phase 1 and authorized publication to the working branch.**

Use this file to implement the work. Use the [system plan](MS4_AUDIT_IMPLEMENTATION_PLAN.md) for architectural reasoning and the [audit findings](audit/CODE_REVIEW_FINDINGS_2026-11-30.md) for the baseline problems. Do not require another full planning exercise before starting a step.

**Accepted by Harel:** incremental delivery, in his November 30 follow-up. This accepts the principle in D01; it does not approve a particular milestone cutoff, every proposed feature choice, or publishing unfinished work.

**Current position:** Phase 2 is implemented locally on `feat/ms4-frontend-cleanup`, after Harel approved the [revised HTML](previews/phase2-review-2026-11-30-v2/phase2-review.html) and authorized implementation. Review the app at **http://127.0.0.1:5175**. Coverage summaries, organized drawers and per-comment tags passed the frontend gate, both desktop/mobile browser suites and isolated backend integration checks. [Evidence and screenshots](evidence/phase2-2026-11-30/README.md). **Update: Harel requested Discussion paste intake before Phase 3; the local increment below is implemented and tested. Next: review the new paste flow. Phase 3 remains unstarted.** Perspectives work stays in Phase 5. Phase 1 is published as `bff5d4f`; Phase 2 is not committed, pushed or deployed to the cloud. Earlier handoff/preview records below are historical.

## How we will work

1. Take the next unchecked step whose dependencies are complete. Make its concrete change, verify it, and record the result here.
2. Keep a step small enough to review independently. If a step grows, split it into named substeps here rather than quietly expanding its scope.
3. At the end of each phase, show Harel the working result and the relevant failure/partial state. A phase is a useful increment; it need not wait for the whole roadmap.
4. Ask only the decision attached to the step currently being worked on. Prepare the indicated preview or example first. Do not send the old D01–D14 questionnaire again, and do not re-ask decisions already made.
5. Continue independent work while a question is pending. Do not implement the dependent product choice without its answer. Routine coding choices do not require a new permission question.
6. Use the release checklist at the end whenever an increment is ready to publish. Local completion is not permission to merge/deploy; current `main` workflows can deploy runtime changes automatically.
7. Mark a checkbox complete only after its completion check passes. Record `commit / evidence / remaining limitation` beside the step. A fixture demonstration is not a live-provider result.

**Sequence:** frontend cleanup → readable evidence → reviewed Discussion paste intake (brought forward by Harel) → one working Claim clarification → reuse it in Discussion → useful agent outputs → optional model fixes → measured speed improvements. Additional history/OCR/research tasks remain explicit at the end. QA is included in every phase.

## Phase 0 — Prepare the implementation checkout

### 0.1 — Isolate the work and record the starting state

- [x] Check the current branch, remote difference and dirty/untracked files. Refreshed November 30 with `git fetch origin main`: local and remote `main` both at `e72a3beee47f585a27e2e23b9f06835e6c294a66`, zero ahead/behind, no tracked edits. Four pre-existing untracked audit/experiment directories were recorded.
- [x] Create a focused frontend branch or worktree without resetting or deleting the local audit evidence/experiments. Created `feat/ms4-frontend-cleanup`; all 1,425 pre-existing audit/experiment files passed the final byte-hash preservation check.
- [x] Use the existing frontend and local-stack instructions; identify the actual running ports before opening the site. No app containers or listeners on the checked frontend/backend ports existed. The verified build served temporarily at `127.0.0.1:4176` in the named Phase 0 preview container; it was stopped after browser checks/captures. No full provider stack was started.

**Files to read:** `apps/web/README.md`, `docs/engineering/environment-setup.md`, `infra/runbooks/discussion.md`.

**Done when:** the correct local frontend is identifiable, the implementation work is isolated, and pre-existing work is preserved. No product decision is needed.

### 0.2 — Establish the frontend baseline once

- [x] Run `npm run check` from `apps/web`; save its result. Native Windows Node 24.3.0 reproduced the existing libuv shutdown assertion (exit `-1073740791`); its 134 tests passed but the overall command failed. The pinned Linux Node 22.23.3 Docker **build target** ran the entire check freshly and passed, including 134 tests and export. Use that documented container command as the reliable build/check path; the Windows crash itself remains unresolved.
- [x] Capture the input, Claim evidence and Discussion Perspectives screens, including an incomplete result. Saved and visually reviewed 12 current desktop/mobile PNGs, including Claim clarification and unavailable Discussion roles. Existing browser suite: **26 passed, 4 live-provider tests skipped**, using the passing container's frontend with intercepted API responses. Prior audit captures remain linked for comparison.

**Done when:** baseline failures are distinguished from new regressions and there is a reliable way to check each frontend change. Do not rerun every backend lane for each cosmetic edit.

**Phase 0 evidence:** [commands, results and screenshot index](evidence/phase0-2026-11-30/README.md). Local fixture-based frontend baseline only; no new Jev/FRED/Vertex/ERE calls, cloud validation, runtime-image release check or product behavior changes. Commit: none; evidence and this checklist update remain local.

## Phase 1 — Ship the already-requested frontend cleanup

**Dependency:** Phase 0. **Result:** the existing workflow becomes clearer without changing factual verification or model behavior.

### 1.1 — Simplify the homepage

- [x] In `apps/web/features/input/InputScreen.tsx`, reduce the repeated large introduction and move the longer explanation below the primary task area.
- [x] Keep the brand and clean white style. Use a short economic-scope explanation; remove wording implying automatic whole-thread import or verification of every possible fact before those capabilities exist.
- [x] Adjust only the relevant rules in `apps/web/app/composer.css`/`globals.css`. Preserve the mode switch and accessible heading/focus behavior.

**Check:** inspect both tabs at desktop and narrow widths; the input remains the obvious primary action and the scope is accurate.

**Done when:** Harel's redundant introductory block is no longer above the task in its current oversized form. No new decision is needed; present the result for normal review.

**Result — November 30:** implemented a compact economic-scope heading and a collapsed explanation below the input. Claim/Discussion desktop and mobile captures inspected; only four homepage screenshot references changed. [Screenshots](evidence/phase1-2026-11-30/README.md#before-and-after-screenshots). Local, uncommitted; Harel's review pending.

### 1.2 — Add a real Claim “Load example” action

- [x] Reuse `LIVE_EXAMPLE` from `apps/web/api/client.ts`, already used by `apps/web/state/workflow.ts`; do not duplicate the text in several components.
- [x] Add the action to `SingleClaimInput.tsx`, wired through its existing text-update path. Keep the loaded text editable and require the normal Analyze action to submit it.
- [x] Preserve the working Discussion example action.

**Check:** after initial readiness completes, clicking Load example changes the field without issuing another analysis request. Exercise editing and submission in the existing frontend/browser tests.

**Done when:** an empty or previously edited Claim can load the example again without a page reload or automatic paid analysis.

**Result — November 30:** Claim reuses `LIVE_EXAMPLE` through its existing change handler and focuses the editable field. Browser checks passed for empty/edited text, no auto-submission or repeated readiness request, retained reference date, and one explicit submission. Discussion's example still passes. [Browser log](evidence/phase1-2026-11-30/browser-windows-final.log). Local, uncommitted.

### 1.3 — Remove Claim's Evidence map without losing evidence access

- [x] Remove the map tab and its unused map-selection UI from `features/workspace/ArgumentWorkspace.tsx`.
- [x] Keep every subclaim result, the selected evidence drawer, relationship gates and statistical context reachable from Claim review.
- [x] Remove only imports/state made unused by this change. Update affected workflow/render assertions and visual baselines after inspecting the new screenshots.

**Check:** open each subclaim and relationship for the PCE → industrial-production example; evidence access still works. Preserve independent factual verdicts.

**Done when:** Claim has one clear evidence view and no missing relationship/source inspection. This removal is already requested.

**Result — November 30:** removed the argument map/tab state and retained the claim cards, evidence drawers and relationship section. One real local PCE → INDPRO run returned two supported factual claims; both drawers and the relationship panel were inspected. The existing frozen ERE profile still reports this pair unsupported, with the relationship not assessed. [Live result](evidence/phase1-2026-11-30/live-claim-summary.json). Local, uncommitted; broader ERE support is later work.

### 1.4 — Put the arbiter above both cases

- [x] Reorder the Perspectives markup in `features/discussion/DiscussionResultView.tsx`: arbiter, then supporting/opposing cases.
- [x] Preserve the original target and appropriate pending/unavailable states. Change display order only; do not change backend generation dependencies.

**Check:** desktop and mobile order, keyboard order, a completed report and a missing-arbiter result.

**Done when:** the assessment leads the page and an unavailable assessment is never displayed as a successful verdict.

**Result — November 30:** arbiter precedes both cases in the DOM and layout. Browser checks passed for keyboard order and completed, pending and unavailable arbiter states on desktop/mobile. These report examples are controlled fixtures, not new live Vertex output. [Browser log](evidence/phase1-2026-11-30/browser-linux-final.log). Local, uncommitted.

### 1.5 — Make source labels and progress understandable

- [x] Replace visible registry-ID labels in the `Narrative`/citation rendering with participant and check labels derived from the registry. Keep exact IDs in technical detail.
- [x] In `DiscussionLiveWorkspace.tsx` and `features/discussion/status-copy.ts`, map current stages to plain language: understanding input, checking facts, preparing cases, preparing assessment.
- [x] Retain detailed processing/provenance behind inspection controls. Preserve errors and partial results; do not disguise stage counts as a time estimate.
- [x] Leave existing temporal controls collapsed and connected. Do not remove reference-date/time-zone semantics before Phase 3 provides contextual questions.

**Check:** source citations open original statements; fact citations open the correct calculation. Pending, failed, cancelled and partial jobs remain distinguishable.

**Result — November 30:** citation labels use author, contribution position and graph check/relationship order; original IDs remain in Citation details. Browser checks open source/fact/relationship citations, and unit checks cover repeated author names and opaque IDs. Progress describes actual running stages, including concurrent work, while terminal/partial messages take precedence. Temporal controls remain connected. [Unit log](evidence/phase1-2026-11-30/unit-tests.log). Local, uncommitted.

**Phase 1 handoff:** run the frontend checks and affected browser flows; show before/after screenshots. Record the remaining gaps plainly: no interactive clarification, paste import or new Claim agent yet. This increment can enter the release checklist independently.

**Phase 1 evidence:** [review index and local handoff](evidence/phase1-2026-11-30/README.md). Complete pinned-container frontend gate passed, including 138 unit/render tests; Windows and Linux browser suites each passed 32 tests with four live-provider skips; nine recorded-provider integration checks passed. One additional real PCE UI request passed. All six local services are healthy and left running. The local reranker is configured active but unavailable (`ValueError`); Phase 1 does not fix its artifact/configuration problem. Interactive clarification, paste import, shortened agent prose, a Claim agent and backend/model improvements remain unchecked later work. Commit: none. Harel's product review and release approval are not implied by these checks.

## Phase 2 — Make the evidence pages readable

**Dependency:** Phase 1. **Result:** users see findings first and can inspect details without reading the entire internal record.

### 2.1 — Build the proposed evidence layout for review

- [ ] Keep the current Claim evidence layout. Add At a glance above the full original argument; retain the current subclaim cards and expanded relationship assessment. Organize View evidence into observations, calculation, source details and the full receipt.
- [ ] Keep the current Discussion evidence layout, including its processing block and full original comments. Add Evidence coverage above Every contribution, classification tags on each comment and the organized Original comment & details drawer. No extra overview page or aggregate filter section.
- [ ] Review a standalone HTML preview first, as Harel requested on November 30. Keep production components unchanged until he reviews the proposal; do not change API contracts to produce the prototype.

**Decision at this step — review the revised HTML:** Harel has chosen the current layouts plus the coverage summaries and organized drawers. Confirm that the revised file reflects that choice before implementation; do not re-ask whether the original argument/comments should be collapsed. The preview also identifies a small status-copy correction: a missing result can mean needs clarification or outside scope, rather than no factual claim.

**Done when:** Harel's response is recorded beside this step and the chosen visible/detail split is concrete.

**Preview prepared — November 30:** [standalone HTML](previews/phase2-review-2026-11-30/phase2-review.html) and [explanation, exact display changes and Jev field mapping](previews/phase2-review-2026-11-30/README.md). Includes actual current-layout screenshots, proposed interactive Claim/Discussion/Perspectives views, and the Discussion-only composition example. This is local design work, not application implementation or approval; 2.1 remains unchecked pending Harel's review.

**Revision requested — November 30, Harel:** keep the current Claim and Discussion evidence pages; add the two coverage summaries and improved detail inspection. Put tags on individual comments. Defer Perspectives presentation until agent work. The first preview's separate composition tab was a design demonstration, not a proposed product route. [Revised HTML and scope](previews/phase2-review-2026-11-30-v2/README.md) supersede the first preview as the current review candidate. This feedback requests another preview; it does not authorize implementation.

### 2.2 — Apply the reviewed additions and organize details

- [ ] Apply the chosen layout in `ArgumentWorkspace.tsx` and `DiscussionResultView.tsx`; extract small display helpers where repeated rendering genuinely warrants them.
- [ ] Preserve original argument/comment text and the current relationship/processing panels while adding the approved summaries and drawers. Derive coverage and missing-result copy from existing statement/execution data; do not alter verdicts.
- [ ] Leave Perspectives presentation and role prose unchanged in Phase 2. Revisit both with prompts/output contracts in Phase 5. Do not move conclusions into a disclosure or shorten the reports here.

**Check:** exercise true, refuted, unresolved and unsupported claims, plus long real-output fixtures. A reader can locate the original source and numerical calculation from the visible result.

**Code-review clarification — November 30:** live Perspectives already does not repeat the full fact inventory. The first preview proposed collapsing original comments and moving report conclusions into details; Harel's revision retains original comment cards and defers report-presentation work. Do not treat those earlier proposals as approved cleanup or invent a duplicate fact table.

**Done when:** the two evidence pages preserve their current layouts, the chosen additions match the reviewed HTML, and each inspected detail remains traceable to its source. Perspectives stays unchanged.

### 2.3 — Show classification tags on each discussion comment

- [ ] Render stance, content and inflammatory-language labels directly on each comment using existing classification fields. Keep the full original comment and author visible.
- [ ] Preserve multiple content types and mixed/neutral/unclear/unknown states. Do not turn unavailable classification into neutral or non-inflammatory. A factual-statement tag is not a factual verdict; a language flag does not characterize a person.
- [ ] Keep the main post identified as the discussion target; do not display its forced self-support stance as an independent supporting comment. Retain classification/extraction uncertainties in detail inspection.

**Decision already given — Harel:** tags belong on each actual comment, not in a separate overview. The revised HTML includes a clearly labeled illustrative discussion in the same evidence page to review overlapping labels, flagged language and unavailable classification. Aggregate counts/filters are deferred, not part of this Phase 2 scope. The audit's interest in counts remains a future consideration; revisit its usefulness before implementing it.

**Check:** a comment containing an opinion and factual premise has both labels on its card; uncertain/unavailable fields remain visibly uncertain. Verify labels against the existing Jev/API fields and cover their presentation in the existing discussion tests. No classifier change is implied.

**Phase 2 handoff:** demonstrate the current layouts with coverage summaries, organized evidence/source drawers, per-comment tags and overlapping/unknown labels. No additional product page or Perspectives redesign. Do not claim a shortened or more faithful agent response until Phase 5 passes.

## Discussion paste increment — brought forward before Phase 3

**November 30, Harel:** requested that whole-discussion paste be implemented and the backend tested now, before Phase 3. This moves the compatible part of 4.1 forward; it does not start shared clarification or independent-target work.

- [x] Default to **Paste a discussion**, retaining **Enter separately** and existing-job editing. Load example fills editable text without creating a job.
- [x] Locally split common author-labelled, paragraph and line formats into an explicit review. Preserve original text/draft ranges; keep quoted/fenced text in its contribution. Review supplied authors, actual main post and reply links; allow split/merge/edit.
- [x] Keep all parsed contributions visible. Require explicit selection within the existing five-source limit and confirmation before submission. Show character/token limits from capabilities; enforce bounded raw input before parsing. No paid import call, truncation or limit increase.
- [x] Submit the reviewed selection as the existing typed batch to the existing Discussion endpoint. No production backend, schema, provider, Docker, Pulumi or dependency change.
- [x] Verify one five-source paste through actual Nginx/FastAPI/durable-worker HTTP with controlled providers; preserve duplicate authors and source-qualified C1 evidence; reload the persisted job; reject six sources at admission. Ten integration tests passed.
- [x] Full pinned frontend gate: 157 tests passed. Windows and Linux desktop/mobile suites: 44 passed and four opt-in live skips each. Visually reviewed the new desktop/mobile input and review screenshots.
- [x] Attempt a real local provider run: one accepted job preserved all five sources exactly and made three Jev calls, then became partial at the existing daily output-token reservation limit. This is live intake evidence, **not** a completed live factual-analysis or agent acceptance result.

**Review:** [http://127.0.0.1:5175](http://127.0.0.1:5175), Discussion → Load example → Review comments. [Execution record and screenshots](evidence/discussion-paste-2026-11-30/README.md). A larger paste shows every contribution and requires explicit selection; keeping existing analysis limits is the implementation choice for this increment, not an inferred team decision to raise them. Phase 2 work remains intact. Nothing from this increment is committed, pushed or cloud-deployed.

**Remaining dependency:** a complete live-provider rerun when the existing daily token reservation has capacity. Do not count the partial run as successful numerical verification. Original/excluded draft text is not persisted with completed jobs. Independent target/factual-only mode, persistent raw provenance and shared clarification remain in Phases 3–4.

## Phase 3 — Complete one real Claim clarification flow

**Dependency:** Phase 2 for display; shared verification remains unchanged until the steps below prove the new path. **Result:** an ambiguous claim can receive an answer on input and continue to evidence without losing other completed work.

Names marked **new** below are proposed production modules to create during implementation, not existing capabilities. Use the system plan's source/identity/budget invariants; implement only the next slice rather than building an unrestricted agent framework.

### 3.1 — Add the typed preparation contract and controlled fixtures

- [ ] Add **new** `packages/contracts/src/antagonist_contracts/preparation.py`: source/predicate IDs, exact spans, interpretation fields, issue category, question/answer references, revision and preparation status.
- [ ] Update `argument.py` for the new version's overlapping source spans and distinct predicate IDs. Preserve old-version validation and the one-predicate/one-execution mapping.
- [ ] Re-export through `models.py`/`__init__.py`, export schemas and regenerate frontend types/guards using the contract guide.
- [ ] Add fixtures for ready, needs-input, partial-ready, failed, cancelled and expired states; include two predicates sharing words.

**Check:** contract tests reject wrong source IDs, stale answers and invalid spans. A controlled frontend fixture renders the states; this is not live grounding acceptance.

**Done when:** Python and browser agree on the new shapes while retained old responses still validate.

### 3.2 — Implement bounded preparation and compile into the existing verifier

- [ ] Add **new** `ml/src/antagonist_ml/inference/preparation.py` and a deterministic adapter beside `grounding_compiler.py`.
- [ ] Retrieve real catalog candidates through `services/api/src/antagonist_api/retrieval.py`; produce one exact-source predicate inventory. Add one bounded repair/retrieval-expansion path, not recursive retries.
- [ ] Use the bounded provider transport for interpretation proposals and focused Jev review of meaning, coverage and ownership. A false but clear assertion must pass interpretation and reach numerical checking.
- [ ] Compile supported meanings into existing `ClaimSpec`/`VerificationCheck`; return typed issues for missing context, unsupported operations, extraction failure, unavailable data/provider and exhausted budget.
- [ ] Add an opt-in preparation mode; keep the legacy route working for comparison. No production imports from `experiments/`.

**Check:** extend `tests/unit/test_grounding.py`, `test_compositional_grounding.py` and contract tests. Verify a compound statement, a false numerical claim and an ambiguous measure.

**Done when:** prepared predicates can feed the existing executor and issues identify the real next action instead of returning generic `no_schema` for every failure.

### 3.3 — Persist Claim preparations and implement answer/execute endpoints

- [ ] Add **new** API `preparation/` service/repository modules and `routes/preparations.py`; reuse `jobs/storage.py` transaction adapters with a separate versioned workflow namespace.
- [ ] Implement Claim create/read/answer/execute actions from the proposed preparation route family. Authenticate owner; use expected revision and idempotency; execute only a server-stored validated plan.
- [ ] Wire bounded preparation work into a distinct worker/runtime entry point and durable dispatch record. Return an acknowledgement and poll status for long work; do not hold an HTTP request or worker lease while the user considers a question. Legacy Discussion workers must not consume the new workflow states.
- [ ] Persist Claim receipts and link each execution to its preparation revision. Use one cumulative usage ledger across preparation, answers and child execution/report jobs.
- [ ] Bound processing, waiting sessions, retention and document size. Release active processing capacity while awaiting input; atomically re-admit before more work. Preserve uncertain provider reservations.
- [ ] Wire capabilities and configuration fingerprints. Keep the new flow disabled by default until its local tests pass.

**Check:** add **new** preparation contract/repository/route tests; cover another owner, duplicate answer/execute, concurrent revisions, expiry, cancellation, restart and full admission capacity. Old Discussion jobs must remain readable and executable under their own compatible implementation.

**Done when:** one fixture-backed create → question → answer → execute → retrieve cycle survives refresh without duplicate application-authorized work or a new budget allowance.

### 3.4 — Connect the chat-like interaction on Claim input

- [ ] Add **new** `features/input/ClarificationPanel.tsx` and an API client/state adapter for preparations.
- [ ] Update `state/use-workspace.ts`: the new flow stays on input during preparation instead of immediately calling `go(1)`. Retain the legacy mode's behavior behind its capability boundary.
- [ ] Show the affected claim, the specific missing field, supported suggestions and “I don't know.” Store the answer as user context, not edited original quotation.
- [ ] Advance only on ready execution or a recorded partial-review choice. Unsupported range predicates remain explicit even if the annual-change predicate is ready.

**Decision at this step — show both examples first:** “If one part remains unresolved, should the user be able to choose ‘Review available evidence’ while keeping that limitation visible?” Recommend yes; keep the normal path on input while questions are pending.

**Check:** answer/edit/cancel/refresh/stale response and mode switching in browser tests. Known unresolved/unsupported work cannot silently appear fully ready; later provider failures become honest partial evidence.

**Done when:** the input interaction is connected to the real preparation API, not a scripted conversation.

### 3.5 — Preserve unaffected results across answers and failures

- [ ] Implement execution fingerprints and dependency invalidation in the preparation service and `orchestration/argument_pipeline.py`.
- [ ] Reuse only checks whose interpretation, source, verifier and evidence/vintage identity still match. Freeze a consistent acquisition policy; a refresh creates a new evidence revision.
- [ ] Recompute dependent gates, ERE and reports; reject late results from superseded revisions. Persist useful facts before a later check fails or the deadline expires.
- [ ] Enforce the session's remaining report budget after edits. If a new report set cannot be reserved, retain facts and show assessment unavailable rather than reuse stale prose.

**Check:** one answer changes one predicate while an unrelated receipt stays identical; changed dates invalidate the right dependencies; budget exhaustion after one good check preserves it through the actual repository path.

**Done when:** evidence reuse and invalidation are demonstrated by stored identities and failures, not just by a UI assertion that work was retained.

### 3.6 — Add the bounded “highest/lowest since” calculation

- [ ] Extend typed operation definitions, compiler and `verification/operators.py`/the relevant quantitative executor for a range extremum comparison.
- [ ] Specify transform, interval boundaries, ties/strict records, required observation coverage and vintage. Retrieve the entire required interval and calculate from it; do not substitute endpoint comparison.
- [ ] Export the calculation evidence and update frontend guards/detail rendering. Keep unsupported cases explicit until this slice passes.

**Check:** higher/lower/tied observations, missing middle period, ambiguous start year, level versus year-over-year rate and a false record claim.

**Done when:** both predicates in the original inflation headline can be checked after sufficient context is supplied, or their actual remaining data/meaning limitation is reported. Do not assume the headline is true or hard-code its expected verdict.

### 3.7 — Run the first real recovery demonstration

- [ ] Run the original headline and a materially different ambiguous claim through the configured production RAG/Jev/FRED path, with a small declared provider batch.
- [ ] Record original input, questions/answers, prepared interpretations, returned checks, usage and screenshots. Compare the compound/false-fact controls with the old route.
- [ ] Use existing authorized validation budgets. If more spending is needed, present the concrete batch and cap before asking for that additional allowance; do not ask Harel to choose every technical tuning limit.

**Phase 3 handoff:** demonstrate a real clarification round trip, an unsupported/unknown case and preserved independent facts. Mark range support separately if it is still incomplete. The new Claim path can be evaluated for release before all Discussion features are finished.

## Phase 4 — Reuse the working preparation flow in Discussion

**Dependency:** Phase 3. **Result:** paste → review attribution/focus → clarify → verify, using the same predicate and evidence rules as Claim.

### 4.1 — Add a reviewed paste draft

- [x] Add `features/input/DiscussionImport.tsx` with a bounded local splitter and reviewed-request adapter. Completed in the early increment above; the wrapper defaults to paste and `DiscussionStructuredInput.tsx` retains structured entry. The existing backend batch endpoint is sufficient for this increment.
- [ ] Extend the draft into the Phase 4 preparation/import contract when persistent raw provenance or model-based import is needed; review that server interface with shared clarification.
- [x] Preserve raw text and original UTF-16 draft ranges locally; recognize supplied author labels, retain quotations, and allow split/merge/correction. Reply links are explicitly reviewed rather than inferred. This does not certify semantic attribution or persist raw source offsets on the server.
- [x] Enforce separate raw-paste byte/token/preview-source bounds before parsing. Show all included/excluded sources and analyzed-token limits; never silently take the first five. No paid parser is used in the early increment.

**Future limit decision, after reviewing the early increment's oversized example:** “For the first paste release, keep the current analysis limit and let the user select the comments, or include a measured limit increase in this increment?” Recommend explicit selection first. This does not approve dropping unselected sources silently.

**Check:** common pasted formats, unknown authors, quotations, wrong parser boundaries and over-limit input. Loading/importing a draft must not start numerical verification.

### 4.2 — Separate comparison focus from participant identity

- [ ] Extend `packages/contracts/src/antagonist_contracts/discussion.py` with an independently attributed target and an explicit factual-only mode. Export types/guards together.
- [ ] Add target selection to the draft preview; never fabricate a main-post participant to satisfy the old shape.
- [ ] Update target-relative classification in `ml/src/antagonist_ml/inference/discussion_classification.py`, the engine and composition helpers. A target change invalidates stance/cases, not unchanged source facts.

**Decision here:** show a thread with two possible disputes and ask whether to select one focus or review facts without cases. Recommend offering both choices; implement the confirmed behavior.

**Check:** normative, mixed and unclear targets; agreement with a reply versus disagreement with the chosen focus; no-target completion without fake failed role records.

### 4.3 — Wire shared preparations into Discussion jobs

- [ ] Add the Discussion preparation route adapter using the Phase 3 service; retain a separate public mode/owner boundary.
- [ ] Change `discussion/engine.py` classification/binding and verification to consume the same reviewed predicate IDs and exact source spans.
- [ ] Update `jobs/repository.py`, `runtime.py`, `settings.py` and `versioning.py` for prepared execution, cumulative reservations, factual-only completion and revision-safe checkpointing.
- [ ] Freeze the full evidence revision before report generation. Reserve enough role capacity; do not let parsing/planning consume the three existing role slots unnoticed.

**Check:** API/contract/job tests plus a clarification in one comment, a refuted claim, a quoted assertion and an untouched independently supported comment. No stale case can survive changed evidence.

### 4.4 — Complete the paste-to-evidence browser flow

- [ ] Connect import review, target choice, questions and execution in `state/use-discussion-workspace.ts` and `DiscussionLiveWorkspace.tsx`.
- [ ] Update evidence coverage and per-comment labels for selected/excluded comments and the confirmed target. Preserve the original conversation for inspection. Aggregate discussion counts/filters were deferred during Phase 2 review; revisit their usefulness before adding them.
- [ ] Run one real mixed discussion and compare it with the equivalent reviewed structured input.

**Phase 4 handoff:** show one ordinary thread, one corrected attribution and one no-target/over-limit flow. Numerical truth, stance and inflammatory classification must remain separate.

## Phase 5 — Improve the agents, then finish Claim's Assessment step

**Dependency:** stable evidence/revision contracts from Phases 3–4. Reuse the active `services/api/src/antagonist_api/discussion/generation.py`; do not revive retired agent scaffolds.

### 5.1 — Freeze the actual evidence packet and shorten the output contract

- [ ] Update `evidence_view`, `messages_for`, `ReportText` and the shared role contract to produce one distinct short explanation per role, its essential limitation and citations. Keep structured source coverage/details without repeating every source in summary and conclusion.
- [ ] Give support and oppose the complete same evidence; give the arbiter that evidence plus both accepted cases. Preserve normative/uncertain positions and source-local authority.
- [ ] Update `DiscussionResultView.tsx` for the new role shape while retaining readers for old stored reports. Keep arbiter-first ordering.
- [ ] Revisit Perspectives presentation alongside the agents, as Harel requested in the Phase 2 review. Show the proposed summaries, conclusion visibility and source-detail arrangement before applying them; the earlier Phase 2 prototype is not approval for those changes.

**Decision here:** show two actual short outputs and ask whether the length/content is informative enough. Start with a few sentences, as Harel requested; do not ask for a word-count policy before there is something to read.

**Done when:** the revised prompts/schema and visible output are a matched implementation, not a display-only truncation.

### 5.2 — Test meaning, attribution and failure behavior

- [ ] Extend `tests/unit/test_discussion_domain.py` and relevant evaluation tests with the audit's accepted negation reversal plus new paraphrases, swapped ownership, unsupported causal language, borrowed corroboration and unresolved-to-verified upgrades.
- [ ] Render factual quantities/status from typed evidence where possible. Retain citation/ownership checks; do not label schema acceptance as semantic certification.
- [ ] Review a bounded real-output set against original text and evidence. Record critical errors and coverage. Keep any optional second-model critic as a separate measured experiment, not an automatic new retry loop.
- [ ] Test a failed case, rejected output and missing arbiter; completed facts must remain available.

**Done when:** the declared release set has no observed critical authority/attribution error and Harel can understand the short outputs. This is bounded release evidence, not a general zero-error claim.

### 5.3 — Add the two-sentence Claim assessment

- [ ] Add a bounded Claim task using the same provider transport and validated evidence builder, with its own contract field and session budget. Input consists of the checks/gates/statistical limits, not fabricated opposing cases.
- [ ] Replace the Discussion-only notice in `ArgumentWorkspace.tsx`; update mode-specific step labels in `state/use-workspace.ts`/`Workspace.tsx`.
- [ ] Keep a deterministic factual summary plus an honest generation-unavailable state when synthesis fails. Generated prose cannot change a factual verdict.

**Decision here:** show the same result with the assessment on its own third step and above the evidence; ask which location Harel wants. Recommend retaining the third step named **Assessment**. Do not decide this by renaming the current empty page early.

**Phase 5 handoff:** demonstrate both modes' useful final output, partial evidence, a failed-generation fallback and correct citations. Stale prose must never render against revised facts.

## Phase 6 — Repair and validate optional ERE/reranker behavior

**Dependency:** the core flow works. Artifact/config diagnosis may happen earlier without blocking frontend tasks; promotion stays separate.

### 6.1 — Verify the real ERE route and fix the profile/configuration mismatch

- [ ] After working authentication is available, read actual API/worker/ERE revisions and flags. Reproduce the PCE/INDPRO request; distinguish a frozen-profile refusal from a service/data failure.
- [ ] Inspect/fix `services/api/src/antagonist_api/orchestration/ere_adapter.py`, `packages/contracts/src/antagonist_contracts/ere_mapping.py` and `services/ere/src/antagonist_ere/live.py` only as the reproduction requires. Test on-demand capability before enabling the API flag.
- [ ] Run the real broader service path with PCE/INDPRO and an eligible CPI/UNRATE control, plus timeout/unavailable cases. Keep independent fact results unchanged.
- [ ] Update `ERERelationshipEvidence.tsx` to distinguish claim period, model history, predictor selection and unassessed causality/direction.

**Done when:** the selected route is verified through the actual service and its result/limitation is explained honestly. No “correlation threshold” is inferred from ADF/BIC.

### 6.2 — Repair the real reranker artifact, then compare modes

- [ ] Reproduce the v2/v3 manifest incompatibility with the actual weights. Rebuild/export a genuinely compatible artifact or restore the validated representation pair; never change only the manifest label.
- [ ] Run actual-checkpoint tests and final image loading, then compare off/shadow/active through retrieval → grounding → factual checking on the same declared cases.
- [ ] Preserve exact-ID/reviewed-alias priority and fallback. Record correct metric selection, incorrect confident interpretation, abstention, final results, latency and versions.

**Done when:** a compatible artifact loads and there is measured end-to-end evidence for promotion. Enabling a flag alone does not complete this step.

### 6.3 — Release optional models independently

- [ ] Pin model/manifest/image identities and verify API/worker capability consistency.
- [ ] Use the release checklist for ERE and reranking separately; test disabling each while factual analysis remains available.

**Ask only if the comparison exposes a real tradeoff:** present measured correctness/coverage/latency differences and a recommendation, then ask Harel which behavior to ship. Do not ask him to decide from raw neural ranking scores.

## Phase 7 — Reduce measured latency

### 7.1 — Measure a complete current run

- [ ] Capture time to first useful evidence, preparation/source/provider/dispatch/role timings, usage and failures for the same representative Claim/Discussion cases.
- [ ] Separate cold starts and queue delays. Use the current output contract; the old experiments are comparison leads, not today's benchmark.

**Done when:** one recorded stage table identifies the actual bottleneck and a concrete next optimization.

### 7.2 — Remove unnecessary repeated work first

- [ ] Fix the measured duplicate preparation, redundant fetch or dispatch/retry issue. Reuse only valid receipts; preserve uncertainty and budget accounting.
- [ ] Re-run the same cases and record the before/after difference. Stop if this achieves an acceptable experience without scheduler changes.

### 7.3 — Add bounded concurrency only where the measurement warrants it

- [ ] Implement either parallel support/oppose over frozen evidence or parallel independent source verification, one change at a time.
- [ ] Replace the relevant single-lease assumption deliberately in `jobs/repository.py`/`runtime.py`/dispatch: per-task ownership, atomic aggregate reservations, cancellation, duplicate delivery, revision-safe merge and an assembly barrier.
- [ ] Keep a sequential reference path and respect Jev/service-wide limits. Test worker death, stale lease, budget contention and cancellation before benchmarking speed.

**Decision only if needed:** show measured speed, cost and error changes, then ask whether the tradeoff is worthwhile. No promised speedup or arbitrary target is required before measurement.

**Phase 7 handoff:** demonstrate faster complete tasks without lost evidence, duplicate authorized work or higher critical-error rates.

## Phase 8 — Complete the remaining product/research items deliberately

These are executable follow-on tasks, not silently rejected requirements. They do not block the earlier working increments. Ask the associated question only when taking up that task.

### 8.1 — Navigation and genuine history

- [ ] Show a small left-navigation preview first: New analysis, current session and recent analyses.
- [ ] **Ask here:** “Should history be limited to this session, or available across devices for the signed-in account?” Explain actual retention/storage implications using the preview; do not call session storage account history.
- [ ] Implement the chosen scope. For account history, add owned list/get/delete/expiry behavior through the server store, wire the sidebar and test two-user isolation and stale/expired records.

### 8.2 — Screenshot intake

- [ ] **Ask when beginning:** confirm whether OCR is the next input increment after working paste intake.
- [ ] Add image limits, OCR-to-reviewed-draft mapping and image-coordinate provenance, reusing Phase 4's correction/attribution workflow.
- [ ] Test uncertain text, crop boundaries and authors; no extracted text becomes verified merely because OCR returned it.

### 8.3 — Signed association and dynamic-modeling research

- [ ] Prepare a concrete example contrasting the existing predictor-selection result with a proposed signed descriptive association. **Ask here** which information Harel wants the user to receive before choosing the statistical output.
- [ ] Define transform, lag, historical window, missingness, uncertainty and interpretation in an experiment; test meaningful positive/negative/inconclusive cases. Do not label “not selected” as “no correlation.”
- [ ] Execute the preserved [dynamic-modeling plan](ERE_DYNAMIC_MODELING_PLAN.md) in its existing experimental scope: matched walk-forward comparisons first, then the mortgage/Treasury study. Keep information timing, vintage, failures and uncertainty in the results.
- [ ] Add a versioned application report only after scientific acceptance. Negative/inconclusive findings remain valid outcomes; no causal or forecasting claim is invented.

### 8.4 — Larger discussions and Harel's additional reranker ideas

- [ ] After bounded import and latency are understood, implement a measured source-limit increase or multiple-target analysis only if chosen; test complete source coverage and budgets again.
- [ ] Before designing another reranker use, ask Harel to explain the idea he reserved in MS4-37. Translate that specific idea into an experimental comparison and implementation step; do not fill it in speculatively.

## Release checklist — use after each useful increment

This checklist is repeated work for each candidate, not a final phase that prevents incremental delivery.

- [ ] **R1 — Review the actual diff.** Confirm the completed steps and remaining limitations. Run relevant component checks and meaningful browser/provider scenarios; a UI-only increment does not need every scientific experiment rerun.
- [ ] **R2 — Check deploy consequences.** A push to `main` can independently deploy API/worker/web. Prepare an exact tested candidate and compatible readers/producers; before every backend runtime-fingerprint change, drain/pin active work or explicitly stop incompatible jobs while preserving their evidence. Do not bypass the fingerprint.
- [ ] **R3 — Review concrete publication with Harel when publication is not already authorized for this increment.** Show the finished diff, checks and intended live effects. Do not ask for speculative deployment permission before the candidate exists.
- [ ] **R4 — Publish and verify.** Use the agreed tracked deployment path; confirm remote SHA, CI and, when deployed, actual component versions/capabilities. Inspect both modes. Rehearse the affected rollback or flag-off path without deleting stored evidence.
- [ ] **R5 — Update evidence and submission material.** Record commit/checks/screenshots, update current component/flow docs and preserve old audit evidence. For the submission candidate, verify the `milestone4` branch/full hash, actual submission receipt, design/test documentation and presentation. Do not infer submission from a GitHub push.

### Commands to reuse

Use the existing component environments/locks and [test guide](../../../tests/README.md). These are commands to run during implementation, not checks claimed to have run for this document.

| Change | Appropriate checks |
|---|---|
| Frontend | From `apps/web`: `npm run check`; affected `npm run test:browser` flows. Inspect screenshots before accepting changed baselines. |
| Shared contracts | From root: `uv run --project services/api --locked python scripts/export_contract_schema.py`; then frontend `npm run contracts:generate`; backend contract tests and frontend guards. |
| Preparation/Discussion/generation/verifier | `just test-api`; targeted real-provider cases after offline checks. Add new tests to the existing lane map where required. |
| Reranker | `just test-rag` plus actual-weight opt-in tests/final image readiness; a skipped checkpoint test is not acceptance. |
| ERE | `just test-ere` and `just test-ml-ere`; separately exercise real on-demand service behavior. |
| Broad release | `just check-all`, relevant browser/integration checks and `just coverage` with the existing backend floor; exact-candidate CI and real user-flow evidence. |

## Audit coverage and progress record

The original audit remains the requirements record. This compact map prevents a requirement from disappearing as work proceeds; it is not another decision queue.

| Audit items | Execution steps |
|---|---|
| MS4-01, MS4-02, MS4-04, MS4-06, MS4-07, MS4-13 | 1.1; Phase 2; preserve economic scope and the discussion-understanding purpose throughout |
| MS4-03, MS4-10, MS4-27 | 4.1–4.4; 8.2 for screenshot input |
| MS4-05, MS4-17, MS4-24, MS4-32, MS4-35 | 4.3; 5.1–5.3 |
| MS4-08 | 1.2 |
| MS4-09, MS4-11, MS4-15 | 1.5; 3.1–3.7 |
| MS4-12 | 8.1 |
| MS4-14 | 1.3 |
| MS4-16, MS4-20 | 5.3 |
| MS4-18, MS4-22 | 1.3; 3.2/3.5; preserve independent results and existing factual gates |
| MS4-19, MS4-23 | 6.1; 8.3 |
| MS4-21 | 3.3–3.5; 4.3; separate APIs/state and shared verification |
| MS4-25 | 4.2; 8.4 if multiple-target support is selected |
| MS4-26 | 2.3; 4.4 |
| MS4-28 | 7.1–7.3 |
| MS4-29 | 1.5; 3.4; 4.4 |
| MS4-30, MS4-34 | 2.1–2.2; 5.1 |
| MS4-31 | 1.4 |
| MS4-33 | 1.5; 2.2; 5.2 |
| MS4-36 | 6.2–6.3 |
| MS4-37 | 8.4, after Harel supplies the idea |
| MS4-38 | Completion checks in every phase; R1–R5 |

When a step finishes, record its ID, change, validation result, commit (if any) and remaining limitation immediately below. Record a decision only when Harel actually gives it.

- **November 30 — Harel:** accepted incremental delivery. No release cutoff or other D02–D14 decision is implied.
- **November 30 — Harel:** authorized Phase 0 only in this execution turn ("ok do phase 0").
- **0.1–0.2 complete locally:** isolated branch, refreshed remote comparison, 1,425 preserved files, a passing pinned-container frontend gate, 26 passing browser checks and 12 reviewed screenshots. [Evidence and remaining environment limitations](evidence/phase0-2026-11-30/README.md). No commit/push/deployment or application changes at that handoff. The next increment then was **1.1, simplify the homepage**; Phase 1 was still unchecked.
- **November 30 — Harel:** authorized Phase 1 and requested the local app running so he can review the changes. This does not authorize Phase 2 or a push/deployment.
- **1.1–1.5 complete locally:** five frontend changes above; 138 unit/render tests, 32 browser checks per OS, nine integration checks and one real PCE UI request passed. Four live-provider checks skipped per browser suite; live Discussion generation was not rerun. [Evidence, screenshots and runtime limits](evidence/phase1-2026-11-30/README.md). All 1,447 pre-existing experiment/audit/Phase 0 files remain unchanged. Local app left running at `http://127.0.0.1:5175`; no commit/push/cloud deployment. Harel's review pending; Phase 2 remains unchecked.
- **November 30 — Harel, review/publication follow-up:** reviewed Phase 1 and said it looked good; asked about later paste intake and processing-detail improvements, then authorized pushing to `feat/ms4-frontend-cleanup` before Phase 2. Docker runtime rebuilt successfully without its runtime cache; 18 pinned Node/Linux web Pulumi tests passed and the npm audit passed. No Docker/Pulumi/dependency changes are required. [Publication scope and evidence](evidence/phase1-2026-11-30/DEPLOYMENT_REVIEW.md). This authorizes the branch push only; Phase 2 and cloud deployment remain unstarted.
- **November 30 — Harel, Phase 2 preview request:** requested explanations of 2.1–2.3 and a standalone HTML before/after review before implementation. [Preview prepared](previews/phase2-review-2026-11-30/README.md), using existing records and a separately labeled classification fixture. Jev's existing stance/content/inflammatory/status fields were traced to the API. No production source or runtime configuration changed; no Phase 2 implementation, approval or push is implied. Phase 1 commit `bff5d4f` is published on the working branch and its [GitHub Tests run](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46448236261) completed successfully.
- **November 30 — Harel, revised Phase 2 scope:** preferred the current Claim/Discussion evidence layouts with the proposed At a glance/Evidence coverage summaries and organized drawers; requested tags on each comment and another HTML before implementation. Deferred Perspectives to agent work in Phase 5. [Revised preview](previews/phase2-review-2026-11-30-v2/README.md) uses captured current markup/CSS, saved results and labeled illustrative tags. No new overview page, production edit, commit, push or deployment. Implementation remains pending his review of the revised file.
- **November 30 — Harel, Phase 2 implementation:** approved the revised preview ("Looks good") and explicitly authorized Phase 2. Implemented 2.1–2.3 locally, preserving the original page layouts and Perspectives reports. Added general coverage/status handling, organized drawers and field-aware per-comment tags. The pinned frontend gate passed 148 unit/render tests; Windows and Linux browser suites each passed 36 tests with four opt-in live checks skipped; nine isolated integration checks passed. Only the four evidence-drawer reference images changed. [Execution record](evidence/phase2-2026-11-30/README.md). Local app is running for Harel's review; no new provider/model run, commit, push or cloud deployment. Phase 3 has not started.

- **November 30 — Harel, Discussion paste brought forward:** explicitly requested bulk comment paste and backend validation before Phase 3. Implemented the bounded local paste/review/batch adapter with the existing analysis limits. Controlled HTTP backend completion passed; one live batch preserved sources but hit the existing daily token reservation limit. [Evidence](evidence/discussion-paste-2026-11-30/README.md). No backend behavior, Phase 3 work, publication or cloud deployment.
