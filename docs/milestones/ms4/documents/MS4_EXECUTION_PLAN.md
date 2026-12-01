# MS4 execution plan

**December 1 corrective increment:** Harel approved restoring the initial
verification flow and simplifying Discussion input before continuing Phase 5.
New submissions show evidence/progress immediately; unresolved Discussion checks
offer one optional recovery round before the agents. This is local, awaiting his
review, and not a publication. See [implementation and checks](PHASE34_EVIDENCE_FIRST_IMPLEMENTATION.md).

**Single Claim follow-up:** Harel requested closing the recovery gap for Claim too.
The [local implementation record](SINGLE_CLAIM_RECOVERY_IMPLEMENTATION.md) covers
initial verification, one optional post-evidence recovery, preserved completed
facts, and current verification limits. This does not start Phase 5 or publish changes.

**Branch publication update — November 30:** Harel explicitly requested publishing
the completed Phase 2 and Discussion paste increment to `feat/ms4-frontend-cleanup`.
The branch change set includes implementation, tests, approved previews and dated
validation evidence. Local-only statements in the implementation records describe
their original checkpoints. Phase 3 is implemented locally with live acceptance open; Phase 4 implementation is local; real-provider acceptance is deferred at Harel's request. Cloud deployment is separate.

**Working checklist · November 30, 2026 · Phases 0–1 complete; Harel reviewed Phase 1 and authorized publication to the working branch.**

Use this file to implement the work. Use the [system plan](MS4_AUDIT_IMPLEMENTATION_PLAN.md) for architectural reasoning and the [audit findings](../audit/CODE_REVIEW_FINDINGS_2026-11-30.md) for the baseline problems. Do not require another full planning exercise before starting a step.

**Accepted by Harel:** incremental delivery, in his November 30 follow-up. This accepts the principle in D01; it does not approve a particular milestone cutoff, every proposed feature choice, or publishing unfinished work.

**Current position:** Phases 0-4 and the early Discussion paste increment are published to `feat/ms4-frontend-cleanup`; Phase 3/4 implementation commit `210ff44` passed both GitHub workflows. [Publication, local runtime and CI handoff](PHASE4_PUBLICATION_HANDOFF.md). Review the UI at **http://127.0.0.1:5175**; Harel subsequently authorized removing ordinary daily limits for his local development identity. See the [capacity correction](PHASE4_CAPACITY_DIAGNOSIS.md). The earlier [manual-review proposal](PHASE4_MANUAL_REVIEW_ALLOWANCE.md) is preserved as superseded history. Claim and Discussion preparation are enabled locally but remain default-off for cloud rollout; no cloud deployment or live acceptance is implied. [Phase 3 report](PHASE3_IMPLEMENTATION_REPORT.md), [Phase 4 report](PHASE4_IMPLEMENTATION_REPORT.md) and [grounding limitations](PHASE3_GROUNDING_FAILURE_REGISTER.md) retain their evidence and open gates. [Phase 5 is now implemented and validated locally](PHASE5_IMPLEMENTATION_REPORT.md) under Harel's subsequent end-to-end authorization; his product review, branch publication and cloud activation remain separate. Earlier handoff/preview records below are historical.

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

**Phase 0 evidence:** [commands, results and screenshot index](../evidence/phase0-2026-11-30/README.md). Local fixture-based frontend baseline only; no new Jev/FRED/Vertex/ERE calls, cloud validation, runtime-image release check or product behavior changes. Commit: none; evidence and this checklist update remain local.

## Phase 1 — Ship the already-requested frontend cleanup

**Dependency:** Phase 0. **Result:** the existing workflow becomes clearer without changing factual verification or model behavior.

### 1.1 — Simplify the homepage

- [x] In `apps/web/features/input/InputScreen.tsx`, reduce the repeated large introduction and move the longer explanation below the primary task area.
- [x] Keep the brand and clean white style. Use a short economic-scope explanation; remove wording implying automatic whole-thread import or verification of every possible fact before those capabilities exist.
- [x] Adjust only the relevant rules in `apps/web/app/composer.css`/`globals.css`. Preserve the mode switch and accessible heading/focus behavior.

**Check:** inspect both tabs at desktop and narrow widths; the input remains the obvious primary action and the scope is accurate.

**Done when:** Harel's redundant introductory block is no longer above the task in its current oversized form. No new decision is needed; present the result for normal review.

**Result — November 30:** implemented a compact economic-scope heading and a collapsed explanation below the input. Claim/Discussion desktop and mobile captures inspected; only four homepage screenshot references changed. [Screenshots](../evidence/phase1-2026-11-30/README.md#before-and-after-screenshots). Local, uncommitted; Harel's review pending.

### 1.2 — Add a real Claim “Load example” action

- [x] Reuse `LIVE_EXAMPLE` from `apps/web/api/client.ts`, already used by `apps/web/state/workflow.ts`; do not duplicate the text in several components.
- [x] Add the action to `SingleClaimInput.tsx`, wired through its existing text-update path. Keep the loaded text editable and require the normal Analyze action to submit it.
- [x] Preserve the working Discussion example action.

**Check:** after initial readiness completes, clicking Load example changes the field without issuing another analysis request. Exercise editing and submission in the existing frontend/browser tests.

**Done when:** an empty or previously edited Claim can load the example again without a page reload or automatic paid analysis.

**Result — November 30:** Claim reuses `LIVE_EXAMPLE` through its existing change handler and focuses the editable field. Browser checks passed for empty/edited text, no auto-submission or repeated readiness request, retained reference date, and one explicit submission. Discussion's example still passes. [Browser log](../evidence/phase1-2026-11-30/browser-windows-final.log). Local, uncommitted.

### 1.3 — Remove Claim's Evidence map without losing evidence access

- [x] Remove the map tab and its unused map-selection UI from `features/workspace/ArgumentWorkspace.tsx`.
- [x] Keep every subclaim result, the selected evidence drawer, relationship gates and statistical context reachable from Claim review.
- [x] Remove only imports/state made unused by this change. Update affected workflow/render assertions and visual baselines after inspecting the new screenshots.

**Check:** open each subclaim and relationship for the PCE → industrial-production example; evidence access still works. Preserve independent factual verdicts.

**Done when:** Claim has one clear evidence view and no missing relationship/source inspection. This removal is already requested.

**Result — November 30:** removed the argument map/tab state and retained the claim cards, evidence drawers and relationship section. One real local PCE → INDPRO run returned two supported factual claims; both drawers and the relationship panel were inspected. The existing frozen ERE profile still reports this pair unsupported, with the relationship not assessed. [Live result](../evidence/phase1-2026-11-30/live-claim-summary.json). Local, uncommitted; broader ERE support is later work.

### 1.4 — Put the arbiter above both cases

- [x] Reorder the Perspectives markup in `features/discussion/DiscussionResultView.tsx`: arbiter, then supporting/opposing cases.
- [x] Preserve the original target and appropriate pending/unavailable states. Change display order only; do not change backend generation dependencies.

**Check:** desktop and mobile order, keyboard order, a completed report and a missing-arbiter result.

**Done when:** the assessment leads the page and an unavailable assessment is never displayed as a successful verdict.

**Result — November 30:** arbiter precedes both cases in the DOM and layout. Browser checks passed for keyboard order and completed, pending and unavailable arbiter states on desktop/mobile. These report examples are controlled fixtures, not new live Vertex output. [Browser log](../evidence/phase1-2026-11-30/browser-linux-final.log). Local, uncommitted.

### 1.5 — Make source labels and progress understandable

- [x] Replace visible registry-ID labels in the `Narrative`/citation rendering with participant and check labels derived from the registry. Keep exact IDs in technical detail.
- [x] In `DiscussionLiveWorkspace.tsx` and `features/discussion/status-copy.ts`, map current stages to plain language: understanding input, checking facts, preparing cases, preparing assessment.
- [x] Retain detailed processing/provenance behind inspection controls. Preserve errors and partial results; do not disguise stage counts as a time estimate.
- [x] Leave existing temporal controls collapsed and connected. Do not remove reference-date/time-zone semantics before Phase 3 provides contextual questions.

**Check:** source citations open original statements; fact citations open the correct calculation. Pending, failed, cancelled and partial jobs remain distinguishable.

**Result — November 30:** citation labels use author, contribution position and graph check/relationship order; original IDs remain in Citation details. Browser checks open source/fact/relationship citations, and unit checks cover repeated author names and opaque IDs. Progress describes actual running stages, including concurrent work, while terminal/partial messages take precedence. Temporal controls remain connected. [Unit log](../evidence/phase1-2026-11-30/unit-tests.log). Local, uncommitted.

**Phase 1 handoff:** run the frontend checks and affected browser flows; show before/after screenshots. Record the remaining gaps plainly: no interactive clarification, paste import or new Claim agent yet. This increment can enter the release checklist independently.

**Phase 1 evidence:** [review index and local handoff](../evidence/phase1-2026-11-30/README.md). Complete pinned-container frontend gate passed, including 138 unit/render tests; Windows and Linux browser suites each passed 32 tests with four live-provider skips; nine recorded-provider integration checks passed. One additional real PCE UI request passed. All six local services are healthy and left running. The local reranker is configured active but unavailable (`ValueError`); Phase 1 does not fix its artifact/configuration problem. Interactive clarification, paste import, shortened agent prose, a Claim agent and backend/model improvements remain unchecked later work. Commit: none. Harel's product review and release approval are not implied by these checks.

## Phase 2 — Make the evidence pages readable

**Dependency:** Phase 1. **Result:** users see findings first and can inspect details without reading the entire internal record.

### 2.1 — Build the proposed evidence layout for review

- [ ] Keep the current Claim evidence layout. Add At a glance above the full original argument; retain the current subclaim cards and expanded relationship assessment. Organize View evidence into observations, calculation, source details and the full receipt.
- [ ] Keep the current Discussion evidence layout, including its processing block and full original comments. Add Evidence coverage above Every contribution, classification tags on each comment and the organized Original comment & details drawer. No extra overview page or aggregate filter section.
- [ ] Review a standalone HTML preview first, as Harel requested on November 30. Keep production components unchanged until he reviews the proposal; do not change API contracts to produce the prototype.

**Decision at this step — review the revised HTML:** Harel has chosen the current layouts plus the coverage summaries and organized drawers. Confirm that the revised file reflects that choice before implementation; do not re-ask whether the original argument/comments should be collapsed. The preview also identifies a small status-copy correction: a missing result can mean needs clarification or outside scope, rather than no factual claim.

**Done when:** Harel's response is recorded beside this step and the chosen visible/detail split is concrete.

**Preview prepared — November 30:** [standalone HTML](../previews/phase2-review-2026-11-30/phase2-review.html) and [explanation, exact display changes and Jev field mapping](../previews/phase2-review-2026-11-30/README.md). Includes actual current-layout screenshots, proposed interactive Claim/Discussion/Perspectives views, and the Discussion-only composition example. This is local design work, not application implementation or approval; 2.1 remains unchecked pending Harel's review.

**Revision requested — November 30, Harel:** keep the current Claim and Discussion evidence pages; add the two coverage summaries and improved detail inspection. Put tags on individual comments. Defer Perspectives presentation until agent work. The first preview's separate composition tab was a design demonstration, not a proposed product route. [Revised HTML and scope](../previews/phase2-review-2026-11-30-v2/README.md) supersede the first preview as the current review candidate. This feedback requests another preview; it does not authorize implementation.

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

**Review:** [http://127.0.0.1:5175](http://127.0.0.1:5175), Discussion → Load example → Review comments. [Execution record and screenshots](../evidence/discussion-paste-2026-11-30/README.md). A larger paste shows every contribution and requires explicit selection; keeping existing analysis limits is the implementation choice for this increment, not an inferred team decision to raise them. Phase 2 work remains intact. Nothing from this increment is committed, pushed or cloud-deployed.

**Remaining dependency:** a complete live-provider rerun when the existing daily token reservation has capacity. Do not count the partial run as successful numerical verification. Original/excluded draft text is not persisted with completed jobs. Independent target/factual-only mode, persistent raw provenance and shared clarification remain in Phases 3–4.

## Phase 3 — Reliable grounding, then real Claim clarification

**Status - November 30 implementation:** the local Claim API, worker, clarification UI, receipt reuse and full range executor are implemented. The bounded live batch is finished, but **Phase 3 acceptance remains open**: the clarified headline still fails the review-score policy and meaningful live receipt reuse is not demonstrated. See the [implementation, test and live-evidence report](PHASE3_IMPLEMENTATION_REPORT.md). Checked implementation tasks are not approval or successful live acceptance.

**Dependency:** Phase 2 and the early Discussion paste increment. **Result:** prepare faithful numerical checks, ask only for genuinely missing meaning/context, and continue after an answer without losing unchanged evidence. Preserve original quotations and keep interpretation readiness separate from factual truth.

Use the [grounding diagnosis](PHASE3_GROUNDING_DIAGNOSIS_REPORT.md) and its [24-case catalog](../evidence/phase3-grounding-diagnosis-2026-11-30/case-catalog.json). Its evidence combines current-code replay of historical real Jev answers with fresh local metadata retrieval; it is not 24 fresh end-to-end website runs.

**Accepted direction:** synchronized preparation/Jev schemas; bounded repair/review; distinct missing-context, interpretation-failure, unsupported-calculation and operational states; preservation of unaffected evidence; full range comparisons. Harel wants improvements to both underlying logic and user interaction. Harel approved offering partial review while unresolved predicates stay visible.

**Two review milestones, in actual implementation order:**

| Milestone | Ordered steps | Review outcome |
|---|---|---|
| A - Reliable grounding | 3.1 evaluation baseline; 3.2 shared contract/Jev mapping; 3.3 demonstrated bug fixes; 3.4 bounded recovery | Review real interpretations, remaining questions and failures before building the persistent interaction. |
| B - Real clarification and complete range checking | 3.5 persistence and selective evidence reuse; 3.6 input clarification; 3.7 range calculation; 3.8 integrated acceptance | Review a real answer-to-evidence flow, unchanged evidence retention and a full interval check. |

**Scope:** implement Claim first, with source/predicate contracts reusable by Discussion in Phase 4. Agent redesign, ERE changes, reranker promotion and general performance work remain in later phases. Names marked **new** are proposed modules. No production imports from experiments or golden answers.

### 3.1 — Freeze the evaluation cases and establish the baseline

- [x] Build a versioned evaluation manifest from the 24 real excerpts. Keep raw and explicitly supplied source-context variants separate. Record source/provenance, intended predicates, definitions, quantities, periods and expected readiness or remaining issue.
- [x] Add controls for clear false claims, overlapping predicates, deliberate series IDs versus prose abbreviations, negation, quotations/ownership, unsupported calculation, unavailable catalog definitions and ambiguous tolerances. Reserve materially different unseen examples before tuning; never feed their labels into inference or repair.
- [x] Separate development/regression cases from final evaluation cases. Mark analyst annotations and disputed interpretations explicitly; an experimental model choice is not automatically a correct label. Raise genuine meaning disagreements when they affect the current step.
- [x] Capture the old route's extraction, retrieval, grounding, required-observation plan and factual results on a small declared live-provider subset under available authorized budgets. Keep replay separate; record skipped/budget-blocked cases without counting them as grounding failures or resetting shared limits.
- [x] Freeze source/context, reference date, evidence vintage policy, code/model/config identities, usage and comparison cases so before/after results are comparable.

**Check:** cases include correct abstentions and clear false assertions that should reach FRED and be refuted. Do not require all 24 examples to become ready.

**Done when:** a reproducible baseline and expected-behavior catalog exist with replay, offline controls and live execution labeled separately. If provider capacity is unavailable, offline work can proceed, but the missing live comparison remains an open milestone-A check.

### 3.2 — Define the preparation contract and Jev mapping together

- [x] Add **new** `packages/contracts/src/antagonist_contracts/preparation.py`: source/predicate IDs, exact spans, interpretation fields, issue category, question/answer references, revision and preparation status.
- [x] Map each preparation field and operation to Jev's named questions/criteria, typed response, deterministic compiler input and browser interpretation. Distinguish provider `confidence` from selected-option probability; neither is a truth probability. Test mappings with the diagnosis cases.
- [x] Update `argument.py` for the new version's overlapping source spans and distinct predicate IDs. Preserve old-version validation and the one-predicate/one-execution mapping.
- [x] Re-export through `models.py`/`__init__.py`, export schemas and regenerate frontend types/guards using the contract guide.
- [x] Add fixtures for ready, needs-input, partial-ready, failed, cancelled and expired states; include two predicates sharing words.
- [x] Define field provenance and separate missing context, ambiguous meaning, interpretation failure, retrieval gap, unsupported calculation/definition, unavailable data/provider and exhausted budget. Specify which issues can ask the user a question. Preserve original quotations and store answers as separate context.
- [x] Test literal quantities and operation meanings across Jev questions, compiler inputs and frontend rendering; do not maintain independent informal required-field lists.

**Check:** contract tests reject wrong source IDs, stale answers and invalid spans. A controlled frontend fixture renders the states; this is not live grounding acceptance.

**Done when:** Python and browser agree on the new shapes while retained old responses still validate.

### 3.3 — Fix the demonstrated extraction and retrieval defects

- [x] Correct acronym-versus-explicit-ID handling consistently in `services/rag_api/chroma_store.py`, `ml/src/antagonist_ml/inference/explicit_ids.py`, the API retrieval adapter and eligibility checks. Cover ordinary PCE price-index wording and real GDP abbreviations while preserving deliberate identifier syntax and explicit definition conflicts.
- [x] Repair compound extraction against the 3.2 contract: retain both unemployment change and resulting level, and all dollar/percentage/level assertions. Compile ordinary supported predicates separately instead of treating every compound sentence as a new arithmetic feature.
- [x] Normalize equivalent date candidates before asking Jev. Merge only identical semantic periods/granularities with preserved provenance; never collapse different plausible dates or lower thresholds to make a case pass.
- [x] Preserve scope and calculation failure causes in `grounding_compiler.py` and result mapping. Remove the misleading unsupported-scope reason `single`; distinguish an interpretation failure from genuinely absent information.
- [x] Validate literal quantities, units, scales and operand roles against their source spans, including table-reference distractors. Do not ask the user to repeat an explicit quantity solely because a model selection is uncertain.
- [x] Add focused regression tests in the existing grounding, compositional, extraction, RAG and contract lanes. Make each fix reviewable independently and run affected checks before combining it with recovery.

**Check:** PCE prices versus spending; real versus nominal GDP; intentional `series id: GDP`; shared-word predicates; percent versus percentage points; cents/person scales; table numbers; distinct date alternatives; false claims and unendorsed quotations.

**Done when:** reproduced defects have specific passing controls, unchanged behavior is retained, and changed live interpretations are compared on the declared subset when capacity is available. More schema-valid results alone do not establish a fix.

### 3.4 — Add bounded context and retrieval recovery

- [x] Add **new** `ml/src/antagonist_ml/inference/preparation.py` and a deterministic adapter beside `grounding_compiler.py`.
- [x] Retrieve real catalog candidates through `services/api/src/antagonist_api/retrieval.py`; produce one exact-source predicate inventory. Add one bounded repair/retrieval-expansion path, not recursive retries.
- [x] Use the bounded provider transport for interpretation proposals and focused Jev review of meaning, coverage and ownership. A false but clear assertion must pass interpretation and reach numerical checking.
- [x] Compile supported meanings into existing `ClaimSpec`/`VerificationCheck`; return typed issues for missing context, unsupported operations, extraction failure, unavailable data/provider and exhausted budget.
- [x] Add an opt-in preparation mode; keep the legacy route working for comparison. No production imports from `experiments/`.
- [x] Bind attributable supplied context to the correct source/predicate before asking for it again. Keep publication date, observation period and evidence vintage distinct; another commenter's suggested meaning is not automatically the original speaker's confirmed claim.
- [x] Preserve real/nominal basis, population, frequency and adjustment through retrieval expansion. Validate actual returned records rather than substituting the nearest available definition.
- [x] Keep the allowance explicit: one initial proposal and at most one repair pass; a targeted retrieval expansion, if needed, belongs to that recovery allowance. Usage remains cumulative; no recursive retry loop.
- [x] Return field-specific questions for genuinely unresolved meaning/context; present interpretation failures and operational errors separately. Compare predicate coverage, definitions, dates, operations and unnecessary questions alongside readiness, latency and usage.

**Check:** extend `tests/unit/test_grounding.py`, `test_compositional_grounding.py` and contract tests. Verify a compound statement, a false numerical claim and an ambiguous measure.

**Done when:** prepared predicates can feed the existing executor and issues identify the real next action instead of returning generic `no_schema` for every failure.

**Milestone A handoff:** show Harel the concrete before/after cases, what was recovered automatically, what still needs input and why. Require fresh production-RAG/Jev checks and at least one ordinary-operation FRED verification after offline checks, within the declared budget. Do not hide a known critical meaning, ownership or quantity regression behind higher readiness. If live checks are blocked, mark the handoff incomplete. Review this result before beginning milestone B's persistent interaction.

### 3.5 — Persist preparations, answers and selectively reusable evidence

- [x] Add **new** API `preparation/` service/repository modules and `routes/preparations.py`; reuse `jobs/storage.py` transaction adapters with a separate versioned workflow namespace.
- [x] Implement Claim create/read/answer/execute actions from the proposed preparation route family. Authenticate owner; use expected revision and idempotency; execute only a server-stored validated plan.
- [x] Wire bounded preparation work into a distinct worker/runtime entry point and durable dispatch record. Return an acknowledgement and poll status for long work; do not hold an HTTP request or worker lease while the user considers a question. Legacy Discussion workers must not consume the new workflow states.
- [x] Persist Claim receipts and link each execution to its preparation revision. Use one cumulative usage ledger across preparation, answers and child execution/report jobs.
- [x] Bound processing, waiting sessions, retention and document size. Release active processing capacity while awaiting input; atomically re-admit before more work. Preserve uncertain provider reservations.
- [x] Wire capabilities and configuration fingerprints. Keep the new flow disabled by default until its local tests pass.
- [x] Implement execution fingerprints and dependency invalidation in the preparation service; reuse the existing verifier/gate/ERE adapters without changing the legacy route lifecycle.
- [x] Reuse only checks whose interpretation, source, verifier and evidence/vintage identity still match. Freeze a consistent acquisition policy; a refresh creates a new evidence revision.
- [x] Recompute dependent gates, ERE and reports; reject late results from superseded revisions. Persist useful facts before a later check fails or the deadline expires.
- [x] Claim has no synthesis/report jobs in this phase; no stale report is reused. When Discussion introduces reports, enforce the session's remaining report budget after edits. If a new report set cannot be reserved, retain facts and show assessment unavailable rather than reuse stale prose.
- [x] Fingerprint meaning, metric definition, operation, quantity/unit/scale, periods, comparator/tolerance, verifier and evidence/vintage identity. Keep preparation revision separate so unchanged checks can retain their receipts.
- [x] Validate free-text answers as context rather than executable plans; preserve answer provenance. An irrelevant or uncertain answer must leave its field unresolved. An answer never resets the session allowance.

**Check:** add **new** preparation contract/repository/route tests for another owner, duplicate answer/execute, concurrent/stale revisions, expiry, cancellation, restart, full capacity and uncertain reservations. Changing only a range boundary preserves the unchanged annual-rate receipt but invalidates the range and dependent assessments. A later budget failure preserves earlier completed checks through the real repository path. Old Discussion jobs remain readable and executable under their compatible implementation.

**Done when:** one fixture-backed create → question → answer → execute → retrieve cycle survives refresh without duplicate application-authorized work or a new budget allowance.

**Dependency gate:** demonstrate both durable continuation and selective reuse/invalidation before connecting the live clarification UI. Keep the new flow disabled by default until these checks pass.

### 3.6 — Connect real clarification on the Claim input page

**Dependency clarification:** the persistence and evidence-reuse checks in 3.5 must pass before real answers can trigger execution through this UI. A frontend conversation alone does not complete this step.

- [x] Add `features/input/PreparationWorkspace.tsx` and `PreparationReview.tsx` (the implemented clarification panel) and an API client/state adapter for preparations.
- [x] Add `state/use-preparation.ts` and capability selection in `features/workspace/Workspace.tsx`: the new flow stays on input during preparation instead of immediately calling `go(1)`. Retain the legacy mode's behavior behind its capability boundary.
- [x] Show the affected claim, the specific missing field, supported suggestions and "I don't know." Store the answer as user context, not edited original quotation.
- [x] Advance only on ready execution or a recorded partial-review choice. Unsupported range predicates remain explicit even if the annual-change predicate is ready.
- [x] Show meaningful interpretation changes after an answer and retain the original quotation. Support free-text context, "I don't know," and irrelevant answers without silently resolving missing fields.
- [x] Run a small real answer-to-evidence example through the preparation API under the declared provider budget before calling this interaction complete.

**Decision recorded:** Harel approved offering **Review available evidence** while keeping unresolved predicates visible. The normal path stays on input while questions are pending.

**Check:** answer/edit/cancel/refresh/stale response and mode switching in browser tests. Known unresolved/unsupported work cannot silently appear fully ready; later provider failures become honest partial evidence.

**Done when:** the input interaction is connected to the real preparation API, not a scripted conversation.

### 3.7 — Implement the full “highest/lowest since” calculation

- [x] Extend typed operation definitions, compiler, `inference/check_periods.py` and the active `verification/compositional_verifier.py` executor for a range extremum comparison. `verification/operators.py` is currently a TODO scaffold, not the runtime executor.
- [x] Specify transform, interval boundaries, ties/strict records, required observation coverage and vintage. Retrieve the entire required interval and calculate from it; do not substitute endpoint comparison.
- [x] Export the calculation evidence and update frontend guards/detail rendering. Keep unsupported cases explicit until this slice passes.
- [x] Include annual-rate lookbacks for every month, bound interval length and observation cost before execution, and report missing periods/over-limit requests explicitly. Never skip a month or replace it with zero.
- [x] Render interval coverage and the competing extreme's date/value. Add an interior-maximum counterexample that defeats endpoint comparison; do not expand this step into general revision, causal or forecasting support.

**Check:** higher/lower/tied observations, missing middle period, ambiguous start year, level versus year-over-year rate and a false record claim.

**Done when:** both predicates in the original inflation headline can be checked after sufficient context is supplied, or their actual remaining data/meaning limitation is reported. Do not assume the headline is true or hard-code its expected verdict.

### 3.8 — Validate the integrated flow and review milestone B

- [x] Run the original headline, a materially different ambiguous claim, a compound claim, a clear false assertion and an unsupported/unknown case through the configured production RAG/Jev/FRED path, with a small declared provider batch.
- [x] Use the 24-case diagnosis catalog as regression material, with raw and explicitly supplied context kept separate. Add unseen examples and clear false/unsupported controls; report interpretation errors, incorrect-ready cases and unnecessary questions, not only readiness. Replay and metadata hit rates do not replace this fresh end-to-end check.
- [x] Record original input, questions/answers, prepared interpretations, returned checks, usage and screenshots. Compare the compound/false-fact controls with the old route.
- [x] Use existing authorized validation budgets. If more spending is needed, present the concrete batch and cap before asking for that additional allowance; do not ask Harel to choose every technical tuning limit.
- [x] Evaluate reserved unseen examples without using their labels for recovery; keep raw/source-context variants and current/original-vintage results separate. Record simulated test answers separately from actual user interaction.
- [ ] Exercise repository/worker/UI behavior for refresh, changed answers, stale results and partial failure after useful evidence. Record preserved/invalidated receipt identities. Complete affected contract, API, RAG and browser checks and the normal release checks for a publication candidate.

**Success criteria:** faithful predicate coverage, definitions, periods, units, quantities and operations; no observed critical incorrect-ready or ownership error in the declared release set; fewer avoidable questions on targeted failures; correct abstention for genuine unknown/unsupported cases; unchanged evidence retained and changed dependencies invalidated. Report counts/denominators, failures, latency and usage separately. Readiness rate, completed jobs and model scores cannot substitute for correctness. This is bounded release evidence, not universal accuracy.

**Milestone B handoff:** demonstrate real clarification, a complete range check, a false claim, an unsupported/unknown case and preserved independent facts. Harel reviews the flow and remaining limitations. A partial increment can be reviewed earlier, but Phase 3 is not complete while approved range support or required live acceptance remains unfinished. Publication/deployment follows separate authorization and release checks. Harel subsequently authorized starting Phase 4 integration with those quality limitations explicitly open; this does not mark the Phase 3 acceptance gate passed.

## Phase 4 — Share preparation across Claim and Discussion, then prepare cloud execution

**November 30 authorization:** Harel requested this revision, a complete Phase 3
grounding failure record, and the start of Phase 4 implementation. This authorizes
local integration work; it does not accept Phase 3 model quality, extend provider
allowances, push changes or deploy. See [grounding failures](PHASE3_GROUNDING_FAILURE_REGISTER.md).

**Entry gate:** the tested Phase 3 contracts, owner/revision checks and evidence
boundaries are reusable. Known interpretation failures must remain visible and
unexecutable. Do not lower the review threshold, guess context or reset budgets
to make integration examples pass. A new attribution/incorrect-ready regression
blocks the affected integration. Broader recovery research stays separate.

**Result:** paste → review sources/focus → prepare each source → clarify or
explicitly review available evidence → verify → generate cases only against
the current evidence revision. Claim and Discussion share preparation semantics;
their public routes, owner boundaries and workflow state remain distinct.

**Already completed; do not rebuild:** `DiscussionImport.tsx`, structured entry,
local raw text/UTF-16 draft ranges, author labels, split/merge/correction,
reviewed replies, explicit inclusion/exclusion and bounded paste intake. Keep
the existing five-source analysis limit and selection behavior. A future increase
requires measured cost/latency evidence and a focused decision, not silent truncation.

### 4.1 — Define and test the shared source boundary

**Implemented locally, November 30:** [progress and verification](PHASE4_IMPLEMENTATION_PROGRESS.md).
Uncommitted. The connected opt-in workflow is recorded in the [Phase 4 report](PHASE4_IMPLEMENTATION_REPORT.md); the earlier progress record preserves the 4.1 checkpoint.

- [x] Add a source-owned Discussion preparation contract without weakening legacy
  `discussion-1.0`/analysis validation. Preserve author, source text, source ID,
  predicate/question IDs, context ownership and preparation revision.
- [x] Add a backend adapter that invokes the existing `PreparationEngine` with
  the caller's control/budget. Do not create a fresh Claim session or allowance
  for every comment, and do not call the public Claim API from the worker.
- [x] Pass only explicitly attached context for the chosen source. Main-post
  text, reply text and other users' claims are not automatic factual authority.
  A reviewer answer records the reviewer's supplied interpretation, not proof
  that the original social-media author confirmed it.
- [x] Export schemas and frontend types/guards together. Verify matched Claim
  and comment requests use equivalent preparation inputs with the same dates
  and supplied context. Keep overlapping predicates distinct and source-scoped.
- [x] Document the next workflow contract: preparation records are not completed
  factual results; the focus is separate from authors; quoted/uncertain ownership
  must pass both preparation and Discussion attribution checks before binding.

**Done when:** controlled contract/adapter tests reject cross-source context,
changed source text, stale/mismatched output and duplicate global identity;
equivalent inputs retain the same checks/issues without another allowance.
This step alone does not activate the new Discussion workflow.

### 4.2 — Integrate durable per-source preparation and one parent budget

- [x] Version the Discussion workflow and add an opt-in capability. Keep old
  stored jobs readable; do not run them through incompatible new stage logic.
- [x] Update `discussion/engine.py`, `jobs/repository.py`, `runtime.py`, `settings.py`
  and `versioning.py`: separate classification, preparation, waiting, execution
  and assembly; persist each source's preparation and facts before advancing.
- [x] Bind source-qualified predicates to classified self-asserted mentions.
  Support several distinct predicates sharing one source span; never use a
  single span-to-one-statement dictionary to discard an overlapping predicate.
- [x] Implement parent-authorized answer/execute actions with revisions,
  idempotency, cancellation and durable continuation. Waiting releases leases;
  duplicate delivery and late results cannot create duplicate work.
- [x] Allocate preparation and report capacity explicitly inside one cumulative
  Discussion allowance. Current three generation calls are for report roles;
  preparation cannot silently spend them. Preserve uncertain reservations,
  daily limits and usage across edits/child tasks; no automatic allowance increase.
- [x] Reuse unchanged source facts, invalidate affected checks/gates/ERE and
  discard stale cases/arbiter. Freeze the current evidence revision before roles.
  If role capacity is unavailable, preserve facts and report that limitation.

**Done when:** a controlled durable multi-comment run survives one clarification,
one failed/unsupported comment, restart, a duplicate answer and later budget
failure without losing an unaffected fact or publishing stale prose.

### 4.3 — Connect discussion clarification and partial evidence

- [x] Connect the existing paste preview to preparations through
  `use-discussion-workspace.ts` and `DiscussionLiveWorkspace.tsx`.
- [x] Show each question with its original comment/author and affected predicate.
  Support free-text answers, “I don't know” and “Review available evidence.”
  An unresolved comment must not prevent inspecting independent completed facts.
- [x] Preserve original conversation text, corrected attribution provenance,
  selected/excluded sources and field-specific failure categories. Do not turn
  an interpretation or provider failure into a request for information already supplied.
- [x] Show concise progress and updated interpretations. Retain per-comment
  stance/opinion/inflammatory labels; numerical truth is a separate dimension.
- [x] Exercise navigation, refresh, cancel, stale polling, answer changes and
  comparison with equivalent structured input on desktop/mobile.

**Decision only when needed:** show a concrete multi-question example for Harel's
review if question grouping/order affects usability. Partial review is already
approved; do not ask for that permission again.

### 4.4 — Separate comparison focus from participants

- [x] Implement independently attributed focus and factual-only mode in shared
  Discussion contracts, classification, composition and the preview UI. Never
  invent a main-post participant to satisfy the legacy request shape.
- [x] When no title/main post is supplied, generate a neutral topic from all selected comments, then ask the reviewer to confirm/edit it. Also offer an explicit topic, selected contribution or facts-only review. Preserve uncertainty and normative/mixed targets.
- [x] A focus change invalidates target-relative stance and cases. Retain facts
  whose actual source/check/context/vintage still matches; if the focus was
  explicitly used to interpret a check, invalidate that dependent check too.
- [x] Complete facts-only jobs without artificial failed-agent records. Keep
  supporting/opposing/arbiter prompt redesign in Phase 5.

**Decision, Harel (November 30):** generate the main topic from all user comments when no main topic/title is supplied. This supersedes the facts-only default in the initial preview. Implementation labels the suggestion as inferred and requires confirmation/editing; facts-only remains optional. The topic is never factual context or a participant assertion.

### 4.5 — Prepare authenticated cloud execution for both workflows

- [x] Choose and implement the preparation dispatch/worker boundary using the
  existing durable adapters. A local polling loop is not the deployed Discussion
  worker's HTTP endpoint; enabling only the API flag is insufficient.
- [x] Extend the existing private Pulumi worker/queue/reconciler with Claim dispatch and default-off switches with matching
  API/worker schema/model/configuration identities, credentials/IAM, bounded
  concurrency/timeouts, recovery, retention and operational visibility.
- [x] Build actual runtime images; test resources with mocks and test the
  authenticated internal execution boundary. Preserve old-flow rollback and data.
- [x] Prepare a concrete preview/rollout/rollback checklist and hosted smoke
  matrix for Claim and Discussion. Cloud apply/promotion remains a later
  explicitly authorized action, not part of “prepare deployment.”

**Done when:** packaging and resource definitions can run the complete intended
workflow; no flag exposes an API whose work has no dispatcher/worker. Record
unverified cloud IAM/state separately from passing local infrastructure tests.

### 4.6 — Validate integration and review the release boundary

- [x] Freeze matched Claim/comment inputs with identical meaning, explicit
  context, reference dates and evidence vintage. Compare predicates, readiness,
  questions, numerical operations and factual results, not raw model wording.
- [x] Test a mixed thread, overlapping predicates, false fact, quoted/unendorsed
  assertion, ambiguous date, unsupported calculation, provider failure and
  unrelated ready comment. Include the Phase 3 failure register as regression
  material; do not relabel its reserved examples as unseen.
- [x] Demonstrate selective receipt reuse and invalidation through repository,
  worker and browser; stale roles cannot survive changed evidence or focus.
- [x] Run the affected backend/contracts/frontend/browser/infrastructure gates.
  Declare a small real-provider evaluation and seek any required additional
  allowance before running it. Prior Phase 3 allowances are not reusable credit.
- [x] Report exact cases, attempted/skipped outcomes, latency and cumulative
  usage. Known safe abstentions remain explicit; new incorrect-ready, source-
  ownership or missing-evidence upgrades block release.

**Validation decision, Harel (November 30):** keep validation offline for now. The
[six-session provider batch](PHASE4_LIVE_VALIDATION_BATCH.md) is deferred: zero
sessions attempted and no allowance/counter changes. Checked items above mean
controlled integration/packaging verification; they do not claim provider or cloud
acceptance. Equivalent checks/results are compared using controlled inference and
observations. Model latency and live accuracy cannot be measured by those tests.

- [ ] Real-provider Claim/Discussion comparison and hosted smoke acceptance:
  deferred by Harel, not a passed gate. Preserve Phase 3 grounding failures.

**Phase 4 handoff:** show an ordinary discussion, corrected attribution, one
answer with unaffected evidence retained, and a facts-only/over-limit flow.
Demonstrate that both modes use the shared engine. Harel reviews remaining known
limitations; implementation/testing, branch publication and cloud deployment
remain separate decisions. ERE/reranker redesign and concurrency optimization
stay in Phases 6–7.

## Phase 5 — Build each side's case and the arbiter assessment, then finish Claim

**Dependency:** stable evidence/revision contracts from Phases 3–4. Reuse the active `services/api/src/antagonist_api/discussion/generation.py`; do not revive retired agent scaffolds.

**December 1 direction from Harel:** supporting and opposing agents must build cases
from their side's actual comments, including inflammatory comments and opinions,
with the factual verification, relationship gates and recorded ERE results. The
arbiter compares both cases against the original evidence. Tone and stance remain
independent; generated prose cannot change factual results.

**Detailed sequence:** [Phase 5 implementation plan](PHASE5_IMPLEMENTATION_PLAN.md)
now orders the offline trace audit, tested case membership/counting, HTML approval,
versioned report migration, durable invalidation and enabled Claim assessment path.
The checklist below records the local implementation. Harel subsequently
authorized end-to-end implementation and tests, superseding the preview pauses.
The [implementation report](PHASE5_IMPLEMENTATION_REPORT.md) separates passing
regression/live checks from unresolved semantic limits; cloud flags remain off.
No publication or deployment is claimed.

### 5.1 — Audit inputs, compute case coverage, then build useful case reports

- [x] Trace `evidence_view`, `messages_for`, `ReportText` and the shared role contract against original sources, actual subclaim receipts, gates and ERE results. Record missing/withheld preparation and recovery evidence before redesigning prompts.
- [x] Build explicit primary-source/point assignments for each side. Keep inflammatory and opinion contributions in their assigned case; preserve mixed, neutral, unclear and unavailable classifications without forcing a side.
- [x] Compute counts/optional percentages in the backend with explicit units, denominators and IDs. Keep comment stance/tone, factual-check outcomes and relationship/statistical coverage separate. Do not equate untested with no correlation or label an entire comment false because one subclaim failed.
- [x] Give support and oppose the same authoritative evidence, with different primary assignments and labelled counterevidence. Give the arbiter that evidence, computed summaries and both accepted cases. Preserve source-local authority and target provenance.
- [x] Version prompts and case/arbiter contracts together: each case explains its talking points, evidence strengths and weaknesses; proposed arbiter output has one comparison paragraph and one assessment/limitations paragraph. Keep full coverage in details rather than repeat every source three times.
- [x] Update `DiscussionResultView.tsx` for the new role shape while retaining readers for old stored reports. Keep arbiter-first ordering.
- [x] Revisit Perspectives presentation alongside the agents, as Harel requested in the Phase 2 review. Show the proposed summaries, conclusion visibility and source-detail arrangement before applying them; the earlier Phase 2 prototype is not approval for those changes.

**Review artifact (completed; Harel review pending):** source-grounded illustrative case/arbiter outputs and computed
counts are in the [HTML preview](../PHASE5_REPORT_PREVIEW.html), distinguished from real model output. Harel can review the two-paragraph arbiter, case length, mixed/unknown handling and counting
rules using those examples. Include a neutral-topic/no-opposition example.

**Done when:** the revised prompts/schema and visible output are a matched implementation, not a display-only truncation.

### 5.2 — Test meaning, attribution and failure behavior

- [x] Extend `tests/unit/test_discussion_domain.py` and relevant evaluation tests with the audit's accepted negation reversal plus new paraphrases, swapped ownership, unsupported causal language, borrowed corroboration and unresolved-to-verified upgrades.
- [x] Render factual quantities/status from typed evidence where possible. Retain citation/ownership checks; do not label schema acceptance as semantic certification.
- [x] Test inflammatory comments on both sides, mixed stance, opinion plus facts, unknown labels, denominator/overlap mistakes, reused receipts, zero eligible checks, unavailable ERE, and no genuine opposition. Verify all submitted comments remain accounted for.
- [x] Review existing real-output receipts and controlled cases against original text and evidence. The subsequent end-to-end testing authorization covered the documented bounded live batch. Record critical errors and coverage. Keep any optional second-model critic as a separate measured experiment, not an automatic new retry loop.
- [x] Test a failed case, rejected output and missing arbiter; completed facts must remain available.
- [x] Freeze roles only after the evidence/recovery choice. Classification, target or evidence changes invalidate membership/counts/cases/arbiter together. Preserve the approved direct-input and evidence-first navigation.

**Validation boundary:** final live development examples were reviewed against
their sources; schema/causal-wording failures were fixed and regression-tested.
Arbitrary negation reversal remains an explicitly reproduced guard limitation,
and inferred-topic stance can remain uncertain. These are not solved by schema
acceptance. Broad semantic acceptance and Harel's readability review remain open;
default-off cloud activation is unchanged.

### 5.3 — Add the two-sentence Claim assessment

- [x] Add a bounded Claim task using the same provider transport and validated evidence builder, with its own contract field and session budget. Input consists of the checks/gates/statistical limits, not fabricated opposing cases.
- [x] Connect the enabled `PreparationWorkspace.tsx` / `ClaimRecoveryWorkspace.tsx` / `use-preparation.ts` Claim path, including its durable assessment action, worker and revision/budget rules. Include the authoritative initial analysis and attributed recovery evidence; not every completed Claim has a preparation proposal. Keep the legacy `ArgumentWorkspace.tsx` path compatible.
- [x] Keep a deterministic factual summary plus an honest generation-unavailable state when synthesis fails. Generated prose cannot change a factual verdict.

**Implemented for review:** the optional third step is **Assessment**, with a factual summary and cited two-sentence explanation. Harel's later product review can revise its location; earlier preview pauses were superseded by his implementation instruction.

**Phase 5 handoff:** demonstrate side-specific cases, a two-part arbiter comparison,
traceable counts/tone summaries, useful Claim output, partial evidence, a failed-generation
fallback and correct citations. Stale prose or counts must never render against revised facts.

## Phase 6 - Integrate and validate ERE/reranker end to end

**December 1 planning revision requested by Harel:** expand this phase beyond
configuration repairs to include full diagnosis, small confirmed bug fixes,
Martin's ERE branch integration, numerical execution, agent/UI context and actual
cloud observability. **Harel subsequently authorized implementation.** See the [Phase 6 report](PHASE6_IMPLEMENTATION_REPORT.md) for local completion evidence and remaining hosted release checks.

**Detailed sequence and acceptance gates:** [Phase 6 implementation plan](PHASE6_IMPLEMENTATION_PLAN.md).
The pinned teammate target is `origin/ERE` at
`8787e1dd495e06fa63675d3421c25e0ad60bbc19`, not an automatically moving branch tip.
It changes 143 files, introduces joint predictors/direction/equations, breaks older
ERE result readers and removes cloud pipeline resources. Integrate in reviewed
increments; do not merge the whole change into the dirty Phase 5 working tree.

**Dependency:** preserve the full [Phase 5 candidate](PHASE5_BRANCH_READINESS.md),
including uncommitted evidence-first/recovery/UI work. Start with reproduced
failure traces and a branch impact review. Define logging at the outset; implement
it alongside each component and verify it in Cloud Logging before cloud acceptance.

### 6.1 - Diagnose and carefully integrate ERE

- [x] **6.1.1 Baseline and branch review:** trace Claim and Discussion through Jev,
  grounding, factual gates, mapping, service execution, validation, storage,
  agents and every relationship UI surface. Reproduce PCE/INDPRO and CPI/UNRATE;
  identify each failure boundary and fix confirmed small bugs with regressions.
  Compare Martin's commit against both our committed and uncommitted work.
- [x] **6.1.2 Numerical correctness and compatibility:** test the old/new fitting
  cores on identical observations; audit transformations, aggregation, lag/control
  selection, equation coefficients, effect arithmetic, stability and failure cases.
  Recommend versioned new results with legacy readers and preserved research
  artifacts; keep infrastructure retirement separate. Review the concrete tradeoffs
  with Harel at this step, rather than accepting all branch deletions in advance.
- [x] **6.1.3 Contract and pipeline integration:** update all Python/schema/TypeScript
  producers and consumers together, including preparation/recovery and Phase 5.
  Verify multi-premise Jev extraction, shared per-comment execution, ownership,
  evidence preservation, dependent invalidation, timeouts and saved-result reads.
- [x] **6.1.4 Agent and UI integration:** provide the actual scoped ERE result to
  Claim/support/oppose/arbiter. Preview targeted relationship-panel changes before
  applying them. Preserve the current input -> live evidence -> optional recovery
  -> agent flow. Show factual prerequisites, model result and inference limits
  separately; no new page or workflow redesign is implied.

**Done when:** actual numerical output is independently checked and visible in
both flows and agent context, with compatible stored results and precise failure
explanations. `Relationship: Not assessed` is not automatically an ERE failure;
a completed in-sample model does not establish causality or logical validity.
Predictor retention is not correlation, and a model-effect sign must retain its
transformation/window/assumption limits.

### 6.2 - Verify the reranker and measure its effect

- [x] **6.2.1 Artifact/runtime diagnosis:** inspect current weights, manifest,
  tokenizer, catalog, embedding and document representation locally and in the
  deployed target. Reproduce any mismatch instead of assuming the old v2/v3 issue
  still exists. Restore/export a compatible pair; never relabel only the manifest.
- [ ] **6.2.2 Paired evaluation:** compare off/shadow/active on fixed candidates and
  full Claim/Discussion/recovery requests. Measure ranking, consumed candidates,
  correct grounding, unsafe grounding, abstention, final facts, latency and resource
  use. Preserve exact-ID/alias priority and fallback; distinguish missing-candidate
  problems and model variation from reranking effects.
- [ ] Show the measured comparison and recommended deployment mode to Harel.
  Keep off/shadow if no defensible benefit is demonstrated; retraining is not an
  automatic part of repairing artifact loading.

**Done when:** real checkpoint/image inference works and its downstream effect is
measured, including negative outcomes. A changed score or enabled flag is not proof
of better verification.

### 6.3 - Prove observability and release independently

- [ ] **6.3.1 Traceable execution:** log both executed and skipped outcomes, sanitized
  reasons, model/config identities and stage durations. Preserve request/job/source/
  link IDs across workers, ERE and RAG. Verify actual successful and unsuccessful
  Cloud Logging traces against saved API evidence, with reproducible queries.
- [ ] **6.3.2 Independent release:** verify Docker/Pulumi configuration, dependencies,
  secrets/IAM, capacity, API/worker parity and independent disable/rollback behavior.
  Preserve stored evidence and historical artifacts. Review resource retirement
  separately; no blind state deletion or coordinated breaking deployment.
- [ ] Run the complete integration/regression checks and exact-commit hosted CI.
  Prepare a concrete rollout and rollback; actual deployment/main merge remains a
  separate decision. Mark cloud checks pending if access or rollout is deferred.

**Local evidence:** see the implementation report for the measured 24-case reranker
comparison and paired GDP grounding failure. Broader repeated downstream retrieval
evaluation, hosted v3/reranker execution, new dashboards and exact-commit CI remain
open. Local UI implementation is complete; Harel's review of copy remains pending.

**Phase 6 handoff:** numerical and integration evidence, branch adoption record,
reranker comparison, agent/UI parity, cloud log receipts for the environment
accepted, independent rollback and known limitations. Give Phase 7 measured stage
timings; do not infer readiness for main solely from optional-model completion.

## Phase 7 — Reduce measured latency

**December 1 checkpoint:** [timings, first optimization and remaining blocker](PHASE7_LATENCY_REPORT.md).
Local ready-stage waits are removed; cloud dispatch and the UI are unchanged.
Full Phase 7 acceptance remains open: the five-source live run reaches its
250,000-input-token job allowance before the last factual check and supporting
case. Resolve this measured capacity issue before considering parallel work.

### 7.1 — Measure a complete current run

- [x] Capture time to first useful evidence, preparation/source/provider/dispatch/role timings, usage and failures for the same representative Claim/Discussion cases.
- [x] Separate cold starts and queue delays. Use the current output contract; the old experiments are comparison leads, not today's benchmark.

**Done when:** one recorded stage table identifies the actual bottleneck and a concrete next optimization.

### 7.2 — Remove unnecessary repeated work first

- [x] Fix the measured unnecessary worker waits; check for duplicate preparation, redundant fetch or dispatch/retry issues. Reuse only valid receipts; preserve uncertainty and budget accounting.
- [x] Re-run the same cases and record the before/after difference. The local wait reduction is verified; the complete experience is not yet accepted.
- [ ] Reconcile the observed per-discussion input allowance with multi-source verification and final report reservations, preserving cumulative usage and bounded provider calls; validate the previously blocked full Discussion before concurrency work.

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

Use the existing component environments/locks and [test guide](../../../../tests/README.md). These are commands to run during implementation, not checks claimed to have run for this document.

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
| MS4-09, MS4-11, MS4-15 | 1.5; 3.1–3.8 |
| MS4-12 | 8.1 |
| MS4-14 | 1.3 |
| MS4-16, MS4-20 | 5.3 |
| MS4-18, MS4-22 | 1.3; 3.2–3.5; preserve independent results and existing factual gates |
| MS4-19, MS4-23 | 6.1; 8.3 |
| MS4-21 | 3.2; 3.5–3.6; 4.3; separate APIs/state and shared verification |
| MS4-25 | 4.2; 8.4 if multiple-target support is selected |
| MS4-26 | 2.3; 4.4 |
| MS4-28 | 7.1–7.3 |
| MS4-29 | 1.5; 3.6; 4.4 |
| MS4-30, MS4-34 | 2.1–2.2; 5.1 |
| MS4-31 | 1.4 |
| MS4-33 | 1.5; 2.2; 5.2 |
| MS4-36 | 6.2–6.3 |
| MS4-37 | 8.4, after Harel supplies the idea |
| MS4-38 | Completion checks in every phase; R1–R5 |

When a step finishes, record its ID, change, validation result, commit (if any) and remaining limitation immediately below. Record a decision only when Harel actually gives it.

- **November 30 — Harel:** accepted incremental delivery. No release cutoff or other D02–D14 decision is implied.
- **November 30 — Harel:** authorized Phase 0 only in this execution turn ("ok do phase 0").
- **0.1–0.2 complete locally:** isolated branch, refreshed remote comparison, 1,425 preserved files, a passing pinned-container frontend gate, 26 passing browser checks and 12 reviewed screenshots. [Evidence and remaining environment limitations](../evidence/phase0-2026-11-30/README.md). No commit/push/deployment or application changes at that handoff. The next increment then was **1.1, simplify the homepage**; Phase 1 was still unchecked.
- **November 30 — Harel:** authorized Phase 1 and requested the local app running so he can review the changes. This does not authorize Phase 2 or a push/deployment.
- **1.1–1.5 complete locally:** five frontend changes above; 138 unit/render tests, 32 browser checks per OS, nine integration checks and one real PCE UI request passed. Four live-provider checks skipped per browser suite; live Discussion generation was not rerun. [Evidence, screenshots and runtime limits](../evidence/phase1-2026-11-30/README.md). All 1,447 pre-existing experiment/audit/Phase 0 files remain unchanged. Local app left running at `http://127.0.0.1:5175`; no commit/push/cloud deployment. Harel's review pending; Phase 2 remains unchecked.
- **November 30 — Harel, review/publication follow-up:** reviewed Phase 1 and said it looked good; asked about later paste intake and processing-detail improvements, then authorized pushing to `feat/ms4-frontend-cleanup` before Phase 2. Docker runtime rebuilt successfully without its runtime cache; 18 pinned Node/Linux web Pulumi tests passed and the npm audit passed. No Docker/Pulumi/dependency changes are required. [Publication scope and evidence](../evidence/phase1-2026-11-30/DEPLOYMENT_REVIEW.md). This authorizes the branch push only; Phase 2 and cloud deployment remain unstarted.
- **November 30 — Harel, Phase 2 preview request:** requested explanations of 2.1–2.3 and a standalone HTML before/after review before implementation. [Preview prepared](../previews/phase2-review-2026-11-30/README.md), using existing records and a separately labeled classification fixture. Jev's existing stance/content/inflammatory/status fields were traced to the API. No production source or runtime configuration changed; no Phase 2 implementation, approval or push is implied. Phase 1 commit `bff5d4f` is published on the working branch and its [GitHub Tests run](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46448236261) completed successfully.
- **November 30 — Harel, revised Phase 2 scope:** preferred the current Claim/Discussion evidence layouts with the proposed At a glance/Evidence coverage summaries and organized drawers; requested tags on each comment and another HTML before implementation. Deferred Perspectives to agent work in Phase 5. [Revised preview](../previews/phase2-review-2026-11-30-v2/README.md) uses captured current markup/CSS, saved results and labeled illustrative tags. No new overview page, production edit, commit, push or deployment. Implementation remains pending his review of the revised file.
- **November 30 — Harel, Phase 2 implementation:** approved the revised preview ("Looks good") and explicitly authorized Phase 2. Implemented 2.1–2.3 locally, preserving the original page layouts and Perspectives reports. Added general coverage/status handling, organized drawers and field-aware per-comment tags. The pinned frontend gate passed 148 unit/render tests; Windows and Linux browser suites each passed 36 tests with four opt-in live checks skipped; nine isolated integration checks passed. Only the four evidence-drawer reference images changed. [Execution record](../evidence/phase2-2026-11-30/README.md). Local app is running for Harel's review; no new provider/model run, commit, push or cloud deployment. Phase 3 has not started.

- **November 30 — Harel, Discussion paste brought forward:** explicitly requested bulk comment paste and backend validation before Phase 3. Implemented the bounded local paste/review/batch adapter with the existing analysis limits. Controlled HTTP backend completion passed; one live batch preserved sources but hit the existing daily token reservation limit. [Evidence](../evidence/discussion-paste-2026-11-30/README.md). No backend behavior, Phase 3 work, publication or cloud deployment.

- **November 30 - Harel, Phase 3 plan revision:** requested the revised ordered plan for review and explicitly reserved implementation authorization until afterward. Split the former grounding step into bug fixes and bounded recovery; moved evaluation first and combined persistence with selective evidence reuse before the UI. Added milestones A/B and early/final real-provider checks. Planning only; no Phase 3 implementation or publication authorized by this request.

- **November 30 - Harel, continue Phase 3:** keep recovery bounded and continue the remaining plan. Implemented the durable repository and selective receipt reuse foundation for 3.5; public worker/routes/budget integration and live clarification remain open. See [implementation progress](PHASE3_IMPLEMENTATION_PROGRESS.md).

- **November 30 - Harel, complete Phase 3 authorization:** authorized the remaining implementation, approved partial evidence review and the bounded 11-session integrated batch while retaining the cumulative $5 Vertex cap. Local API/worker/UI/range implementation and validation are recorded in [the report](PHASE3_IMPLEMENTATION_REPORT.md). Live acceptance remains open; Harel has not accepted the candidate or authorized publication/deployment in this step.

- **December 1 - Harel, Phase 5 planning revision:** requested side-specific cases
  that include inflammatory/opinion comments, factual subclaim checks and available
  relationship/ERE evidence, followed by an arbiter comparison and assessment.
  Updated [the detailed plan](PHASE5_IMPLEMENTATION_PLAN.md) and Phase 5 checklist.
  Proposed counting rules, mixed/unclear treatment and two-paragraph arbiter remain
  reviewable at the preview checkpoint. This request authorizes planning, not
  Phase 5 implementation, publication or new paid validation.

- **December 1 - Harel, Phase 5 execution:** authorized implementation and testing
  end to end, including regression fixes. Cases/coverage, arbiter and durable Claim
  assessment are implemented locally. The [report](PHASE5_IMPLEMENTATION_REPORT.md)
  records actual test/live outcomes and remaining semantic/classification limits.
  No commit, push or cloud deployment occurred for this increment.
