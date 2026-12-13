# MS4 product and reliability implementation plan

> **Evidence availability.** The local filenames cited below identify materials outside Git. The [archive guide](../../../../archive/README.md#local-evidence) lists the corresponding public records and their limits.

**November 30, 2026 · Detailed proposal for Harel's review. Implementation is not authorized by this document.**

**Baseline:** local `main` at `95c8ec376568dba8a514045e1c4b651d6b41eb9b`.  
**Inputs:** [Harel's 38 completed audit observations](../audit/audit-harel.md), [code/test findings](../audit/CODE_REVIEW_FINDINGS_2026-11-30.md), and the existing experiments and plans linked below.  
**Decision owner for this review:** Harel. Team availability, work assignments and agreement have not been inferred.

**Publication scope:** this plan and its supporting audit/planning documents are shared on `main` for review. Raw audit receipts and the November 29 experiment directories remain local. References into those directories identify the development evidence; they do not imply those artifacts were published or independently accepted.

The recommended order is: **agree the user experience and make safe frontend improvements; establish shared meaning and revision contracts; implement real grounding recovery; connect reviewed discussion intake; improve evidence-based explanations; validate optional models; optimize measured bottlenecks; release a tested coherent version.** QA starts with the first change and continues through every stage.

Frontend work comes first because that is Harel's priority and it exposes what the product needs to communicate. Shared contracts come before functional clarification, import and new summaries because those features must agree on whose claim is being checked, which interpretation was approved, and which evidence is current. Concurrency comes late because faster execution of inconsistent or stale work would amplify the existing problems.

## How to review this plan

Start with sections 1–4 for the product, proposed decisions and sequence. Sections 5–13 define the work packages, their effects and exit criteria. Sections 14–18 cover acceptance, release, scope and complete audit traceability.

Every **recommended default** below is a proposal Harel can change. A decision marked “before P…” need not block drafting or unrelated work, but must be resolved before that dependent behavior is implemented or released. No unanswered question is treated as approval.

### Relationship to earlier documents

| Document | How this proposal uses it |
|---|---|
| [Original MS4 plan](PLAN_MS4.md) | Preserve the course requirements and existing work. This is a proposed audit-driven execution layer, not a declaration that old tasks are complete. |
| [Grounding recovery proposal](GROUNDING_RECOVERY_IMPLEMENTATION_PLAN.md) | Retain bounded planning, exact attribution, typed compilation and independent facts. This proposal **replaces its proposed limits** of unchanged layout and edit/recheck-only recovery with input-page clarification and revision-aware continuation. Its five-generation-call estimate is insufficient for import plus repeated clarification. |
| [Dynamic-modeling plan](ERE_DYNAMIC_MODELING_PLAN.md) and [review](ERE_DYNAMIC_MODELING_REVIEW.md) | Preserve as scientific workstreams. Neither becomes an implemented forecasting or causality capability through UI work. |
| Grounding (`grounding-recovery-2026-11-29/README.md`), Discussion (`discussion-recovery-2026-11-29/README.md`), ledger experiments (`discussion-ledger-2026-11-29/README.md`) | Reuse development cases and lessons. Implement production-owned code; never import experimental stores, golden answers or experiment modules into the application. |
| Completed MS3/MS4 audits and November 30 findings | Preserve as dated evidence. Do not rewrite observations to make them agree with this proposal. |

## 1. Product outcome and boundaries

The product should help a person understand an economic argument or discussion: **what people claim, what the data establish, where reasoning remains uncertain, and what each defensible case amounts to after removing conversational noise.** It should feel extensible to other domains without advertising general-purpose fact checking today. Reduction of confirmation bias is the motivation, not a measured result we can claim.

The completed target experience must satisfy these rules:

1. Keep the clean white design and familiar brand. Improve hierarchy, wording and interactions before considering a visual rebrand.
2. Preserve original text and speaker ownership. A model interpretation and a user's clarification are separate records, never silently substituted into the quotation.
3. Keep factual results independent. Failed required facts can defeat an argument as stated; they do not automatically falsify its conclusion or another participant's claim.
4. Distinguish factual checks, the prerequisite gate for a relationship, statistical context and generated interpretation. No single “truth score” combines them.
5. Ask for missing meaning when the user can supply it. Do not ask users to solve an unsupported operator, unavailable provider or exhausted budget.
6. Preserve useful completed work and explicitly identify unresolved, unexecuted or excluded material.
7. Let both case builders see the full evidence. Preserve disagreement and unequal evidential strength without forcing a winner or artificial balance.
8. Make every short explanation traceable to readable source/check references. A participant quote establishes what they said, not that it is true.
9. Keep Claim and Discussion public workflows and state separate while sharing preparation, verification and evidence rules internally.
10. Optional model failure must not remove completed factual evidence. New features are promoted individually only after their acceptance gates pass.

## 2. Decisions for Harel, with recommended defaults

**November 30 review update:** Harel accepted the incremental-delivery principle in D01. He did not select a particular release cutoff or accept D02–D14 as a batch. The [execution checklist](MS4_EXECUTION_PLAN.md) now supplies the actionable sequence and raises remaining questions only at the relevant step. The other defaults below remain proposals.

| ID | Decision and recommended default | Why / alternative | Needed before |
|---|---|---|---|
| D01 | Deliver in coherent increments; retain the full roadmap. Choose the MS4 cutoff from tested capabilities, not from how much code can be written. | The complete recovery, modeling and concurrency work is larger than a final-day patch. An unfinished feature should not replace a reliable flow. | P0 release scope |
| D02 | Claim keeps three steps: **Your input → Claims & evidence → Assessment**. Discussion keeps **Your input → Claims & evidence → Perspectives**. | Satisfies the requested short Claim assessment without an empty cases screen. Alternative: place Claim assessment directly above its evidence and use two steps. | P1 |
| D03 | Evidence page emphasizes facts and coverage; Perspectives emphasizes interpretation. Use the visible/detail split in section 3. | Reduces duplication while preserving evidence access. Harel should review what stays visible. | P1 |
| D04 | Remain on input while answerable clarification is pending. Offer an explicit **Review available evidence** action when the user cannot answer or chooses to defer. | Avoids both premature navigation and losing all useful work. This deliberate partial-result exception needs Harel's confirmation. | P3 |
| D05 | Whole-thread paste first, with an attributed preview. Keep current analyzed-source limits initially; show exclusions and require scope selection. Plan OCR as a later increment. | Parsing a thread is different from promising to verify every comment. Increasing limits needs budget, storage and latency evidence. | P4 |
| D06 | Separate the comparison target from the source list. Ask the user to select/confirm one focus; permit factual review without comparative cases when none is clear. | Never invent a main-post speaker or force multiple disputes into two camps. Multi-topic grouping is a later extension. | P2/P4 |
| D07 | Claim assessment: about two sentences. Discussion: two to four sentences per role, initially aiming for 40–90 words, with an arbiter allowance up to 120 when a material limitation requires it. | Proposed writing targets, not mechanical truncation or accuracy guarantees. Evidence details remain accessible. | P5 |
| D08 | Reuse the existing report transport for a bounded Claim assessment after the Discussion evidence/output contract is sound. Deterministic status language remains authoritative; generated prose cannot change verdicts. | A template-only factual summary is the explicit fallback. Building a separate autonomous “judge” would add inconsistent authority. | P5 |
| D09 | First expose ERE's actual predictor-selection result honestly. Develop signed descriptive association as a separately evaluated output; do not invent a correlation cutoff. | “Not selected” is not “no correlation.” A signed result requires an agreed statistic, transformations, history and uncertainty. See P6. | P6 statistical output |
| D10 | Initially use a small navigation area for New analysis and the active session. Add genuine recent/account history only with owned retrieval and retention behavior. | Session storage is not account history. Full history remains planned, with search/cross-device scope to review. | P1 navigation / P2 persistence |
| D11 | Count analyzed comments separately from the main post. Show overlapping opinion/factual/inflammatory categories and mixed/neutral/unclear stance; prefer counts to percentages for tiny samples. | Classification is not truth, and the selected sample is not the whole conversation. | P4 composition |
| D12 | Retain a model-assisted interpretation proposal plus focused Jev review, followed by deterministic execution; benchmark against the existing route. | This is the experimental recommendation, not proof that another LLM call improves results. A new planner has independent budgets/configuration. | P3 |
| D13 | Release screening requires zero observed critical factual-authority, attribution or causal-upgrade errors on the declared reviewed suite, alongside recorded coverage/failure rates. | A finite suite cannot establish zero general error. A second model judge is optional supporting evidence, not an acceptance authority. | P5/P8 |
| D14 | Keep additional reranker uses unscoped until Harel explains his ideas. | Do not invent the feature, its value or its priority. Current reranker repair/evaluation proceeds independently. | Any new reranker use |

No additional question is needed to draft the rest of this document. Deadline exceptions, actual implementation availability and hosted-deployment access should be verified during P0; they affect scheduling, not the correctness of the proposed dependency order.

## 3. Proposed user journeys

### Shared input and presentation

Use one compact brand/header and one sentence explaining economic scope and the evidence-based comparison purpose. Move the longer explanation below the main task area. Replace promises to “test every fact” or automatically handle an entire conversation with copy matching actual supported scope.

Both modes have a visible **Load example** action. It fills editable text without submitting or making paid calls. Offer at least a straightforward working example and a clearly labeled clarification example; validate them against the intended outcome rather than hard-code factual verdicts.

Keep dates and time zones out of the default form. Preserve them internally and show contextual questions when relative wording requires them. Display the resolved period in evidence. Submission time, observation period and release vintage remain different concepts.

| Screen | Visible by default | Available through inspection |
|---|---|---|
| Claim input | Argument, example action, current interpretation question and next action | Proposed interpretation, supporting original words, advanced temporal context |
| Claim evidence | Short factual coverage statement; each subclaim's result; asserted relationship and factual gate | Original quotation, metric/period, observations, calculation, FRED reference, statistical context, provenance |
| Claim Assessment | Approximately two sentences explaining what is established and what remains unestablished | Links to the relevant facts and relationships |
| Discussion input | Paste box, example, reviewed source preview, comparison focus and analyzed scope | Split/merge/edit attribution, reply correction, advanced context |
| Discussion evidence | Coverage summary, participant contributions and factual statuses, small composition overview | Full original conversation, classification reasoning/uncertainty, calculations, relationship details and provenance |
| Discussion Perspectives | Arbiter first; supporting and opposing cases beneath it | Cited source/check details and optional longer contribution assessments |

Remove Claim's Evidence map tab, preserving relationship inspection elsewhere. Give source references human labels such as “Alex's comment” and check references labels such as “Unemployment, June 2020 — data and calculation.” Internal IDs remain in technical detail.

### Claim clarification flow

1. Submit the original argument. Stay on input while the engine prepares an interpretation. It must extract enough structure to identify questions, but does not need to show the full decomposition yet.
2. Ask one focused question at a time, or a compact group of tightly related fields. Explain which statement it affects and why the answer changes the check. Suggestions must come from retrieved definitions or cited context.
3. Keep earlier answers visible/editable. “I don't know” retains an unresolved issue; it never selects a default metric silently.
4. After preparation is ready, proceed to numerical verification and evidence. If the user explicitly chooses partial review, retain every unresolved/unsupported predicate and identify the limited scope.
5. Later edits create a new revision. Reuse only unchanged valid evidence; replace dependent results and prose. Show the previous revision until the new one is ready, clearly labeled rather than mixed together.

For the inflation headline, ask for the measure and observation period only if missing. Retain the annual-change and “highest since May” predicates separately. A working annual percentage check alone is not completion of the headline.

### Discussion flow

1. Paste the conversation. A draft parser identifies source boundaries, labels and reply links while preserving the raw input.
2. Review uncertain attribution and choose the analyzed subset when current limits are exceeded. Show included, excluded and total supplied sources before paid verification.
3. Confirm the comparison target or choose factual review without cases. A target can reference source text or a separately labeled user framing; it never becomes a fabricated participant assertion.
4. Prepare all selected sources with the same predicate representation; resolve necessary questions on input.
5. Verify eligible assertions and show facts/coverage progressively. Opinions, questions, inflammatory language and quoted material remain visible without receiving fabricated numerical verdicts.
6. Generate both cases from one frozen evidence revision, then the arbiter. Present the arbiter first even though it executes last.

## 4. Dependency order and parallel work

```mermaid
flowchart TD
    P0[P0 Baseline, scope and release controls] --> P1[P1 Complete UX prototype and safe frontend improvements]
    P0 --> P2[P2 Shared contracts, revisions and compatibility]
    P1 --> P3[P3 Grounding and real clarification]
    P2 --> P3
    P2 --> P4[P4 Thread import, target and composition]
    P3 --> P4
    P3 --> P5[P5 Concise faithful reports and Claim assessment]
    P4 --> P5
    P0 --> M[Artifact and environment diagnosis in parallel]
    M --> P6[P6 ERE and reranker validation/promotion]
    P3 --> P6
    P5 --> P7[P7 Measured performance work]
    P4 --> P7
    P1 --> P8[P8 Release and submission gates]
    P5 --> P8
    P6 -. promotion only if enabled .-> P8
    P7 -. only if enabled .-> P8
```

P1's existing-contract UI changes can form an early candidate after their own P8 checks; they need not wait for the entire graph. P6 features can stay disabled with truthful UI while the core recovery candidate is evaluated; accurate capability/limitation copy and optional-failure checks are always required. P7 is not a prerequisite to a correctness release if measured latency is acceptable. A P8 gate applies to every candidate, not only the final roadmap version.

Parallel work can include frontend previews, typed fixtures, artifact/environment diagnosis and course documentation. Avoid concurrent edits to shared contracts, `generation.py` or the job repository without an agreed integration owner. Parser prototypes and statistical research may run in experiments while their production dependencies are being built.

## 5. P0 — Freeze the baseline and make releases deliberate

**Why first:** the current audit is a useful baseline, but real cloud settings remain unverified and source changes can trigger automatic deployment.

Work:

- Preserve audit screenshots, reports, experiments, original plans and current dirty/untracked work. Use an isolated feature branch/worktree for implementation after authorization; do not reset the user's checkout.
- Record code SHA, schema versions, intended images, catalog/document policy, model identities and flags. Refresh actual cloud revisions/capabilities after authentication; do not treat checked-in defaults as deployed facts.
- Build the regression matrix in section 14 before changing behavior. Include both original failing examples and materially different examples, plus partial/failure flows.
- Reproduce the Windows build-shutdown issue with the repository's supported Node/locked container setup. Diagnose the broken native ERE environment separately from service bugs; use component locks rather than a root installation.
- Inspect the reranker manifest/representation mismatch and on-demand ERE readiness in parallel. Do not enable either as a shortcut.
- Record the tested startup path, current latency/cost counters and actual time available. Choose the first coherent candidate and code-freeze point with Harel.
- Establish merge/deployment controls described in section 15 before touching production-bound runtime code.

**Exit:** reproducible baseline; protected work retained; regression inputs identified; proposed scope and release path recorded. Cloud credentials may remain pending without blocking local design, but no hosted-readiness claim is allowed.

**Affected surfaces:** environments, artifact identity, CI/deploy workflows, documentation. No application semantics change in P0.

## 6. P1 — Make the product flow understandable first

**Depends on:** P0 baseline; D02/D03/D10 for implementation choices. P2 contract sketches should inform previews.

Build a complete desktop-first preview using realistic short and long responses, including unresolved input, partial results, no comparison target, rejected generation and optional ERE failure. Keep preview fixtures visibly separate from live results. Review this with Harel before committing to expensive backend interactions.

Then implement the changes supported by today's contracts: homepage hierarchy, explicit Claim example action, removing the Claim Evidence map, arbiter-first layout, readable citation labels, less default-visible provenance, and user-facing progress vocabulary. Do not merely hide all warnings or truncate agent paragraphs. Content cannot claim a clarification answer was applied before P3 exists.

Use progress stages such as “Understanding the input,” “Checking the facts,” and “Preparing the assessment.” Show source/check counts when known. Do not turn a completed-stage fraction into an ETA. Give technical failures, unsupported cases, empty input and cancellation distinct readable states.

The initial sidebar/navigation is small: New analysis, the current mode/session, and help. Full history is not a cosmetic menu item; its persistence work is in section 16.

**Exit:** Harel can review the full intended flow; safe existing-contract changes work with the actual API response shapes; desktop and existing mobile regressions pass; source/relationship inspection remains reachable; example loading has no inference side effect.

**Rollback:** revert the presentation change independently; no job/data migration should be required for this early slice.

## 7. P2 — Establish shared contracts and continuation semantics

**Depends on:** P0 and agreed flow/target decisions. This is the main architectural foundation, not a generic refactor.

### 7.1 One representation of meaning

Extend the shared contract authority and its re-exports, schema exports, generated frontend types and runtime guards together. Preserve the one-predicate → one-execution → at-most-one-numerical-result invariant. Multiple predicates may share exact source spans, but must have distinct IDs and meanings.

| Proposed record | Required information and invariant |
|---|---|
| Source revision | Original raw input, source identity, exact text/offset mapping and reply relations. Unicode/code-point handling must be consistent in Python and browser code. |
| Predicate | Stable identity within a frozen revision; exact supporting source spans; readable interpretation; ownership/quotation/endorsement; metric, operation, transformation, periods, quantity and units. |
| Interpretation issue | Category, affected predicate/field, evidence for the issue, user-answerable flag and appropriate next action. No generic `no_schema` message for every failure. |
| Clarification | Question ID, allowed field(s), expected revision, answer/suggestion provenance and explicit unresolved/deferred state. |
| Preparation revision | Immutable source/target/context and validated predicate inventory, coverage status, public implementation identity, bounded usage and expiry. |
| Comparison target | Text, descriptive/normative/mixed/unclear kind, provenance and source references where applicable. Separate from participant ownership. |
| Execution/evidence reference | Predicate interpretation fingerprint, data/vintage/acquisition identity, verifier version and result. Reuse requires compatibility across all relevant fields. |
| Report | Evidence revision, target revision, role, concise narrative and its citations/limitations. A report cannot attach to a different current revision. |

Version the new analysis/argument/discussion families deliberately. The older proposal's version numbers are candidates, not a guarantee that they remain available. Readers must recognize retained old records under their old rules; do not retroactively allow overlap in an old schema. A feature flag selects a method, not an undocumented wire shape.

### 7.2 Recommended continuation architecture

Use **separate owner-scoped preparation sessions for Claim and Discussion**, backed by shared preparation/revision code and the existing SQLite/Firestore storage adapters. Keep the current synchronous Claim and durable Discussion APIs compatible. Do not store authoritative plans or billable budgets only in the browser.

Provisional route families, to finalize in the contract checkpoint:

| Interface | Proposed role |
|---|---|
| `POST /api/v1/claim-preparations` and `POST /api/v1/discussion-preparations` | Create a bounded owned preparation from the relevant mode's input. |
| `GET /api/v1/{mode}-preparations/{id}` | Resume/read current preparation state with no new paid work. |
| `POST /api/v1/{mode}-preparations/{id}/answers` | Submit typed answers against an expected revision and idempotency key; return a new immutable revision. |
| Existing Claim/Discussion submission routes, extended through a versioned request variant | Consume a server-validated prepared revision. Never trust a client-supplied executable plan. |

These routes do not exist yet. They avoid routing Claim through a Discussion endpoint. Long preparation work must use bounded durable stages with polling, rather than holding a browser connection open for an unbounded conversation. Reuse repository primitives, but give preparation records a separate versioned workflow type/namespace; do not make legacy workers interpret new waiting states.

Lifecycle: `draft → preparing → needs_input / ready / partial_ready / failed`; answers return through `preparing`; execution consumes a frozen ready revision. Cancellation and expiry are explicit terminal states. Waiting for the user holds no worker lease or provider slot. Retention expiry and active processing deadlines are separate. An explicit partial-review choice is recorded, not inferred from elapsed time.

`ready` means no known required interpretation issue prevents the requested execution; it does not guarantee that later data/provider calls will succeed. Known unsupported predicates or unresolved interpretation issues produce `partial_ready` and advance only after the user's explicit partial-review choice. Data/provider failures first discovered during execution produce an honest partial evidence result; they are not retroactively labeled as questions the user should have answered.

Waiting sessions must also release **active processing/admission capacity**, not just leases: two idle questionnaires must not occupy the current global two-active-job allowance for days. Bound owned waiting sessions separately, enforce expiry, and atomically re-admit work on answer or execution. A busy response preserves the answer/draft without charging for unscheduled work.

The proposed session boundary adds persistence and orchestration to Claim when enabled. Deployment must therefore provide the configured store/worker capability; legacy Claim remains available when preparation is disabled. Prototype this lifecycle before committing to a generalized workflow rewrite.

### 7.3 Revision and invalidation rules

| Change | Recompute | May remain reusable |
|---|---|---|
| A predicate's measure, period, operation or numerical interpretation | That check; dependent gates/ERE; all affected reports | Unrelated checks with identical evidence fingerprints |
| Source text/boundaries/ownership | Affected extraction, binding, classification and dependent evidence | Only unaffected source revisions, never offset matches guessed across edited text |
| Comparison target only | Target-relative stance, composition-by-side and all cases/arbiter | Source factual checks, provided the target did not supply their interpretation context |
| Classification correction only | Relevant composition/report content | Numerical results whose interpretation/ownership did not change |
| Data refresh, vintage policy, verifier or semantic implementation change | Every dependent execution; then gates/ERE/reports | Old revision remains inspectable, not current |
| One role rejected/unavailable | That report workflow as explicitly permitted; arbiter unavailable until prerequisites hold | Completed facts and the other accepted case, visibly incomplete |

Use compare-and-swap revision checks and idempotency for answers/execution. Duplicate clicks cannot charge twice; an older answer cannot overwrite a newer revision. A new revision cannot reset the session's cumulative usage or evade daily admission limits. Preserve uncertain provider-call reservations on retries.

Use one server-owned cumulative usage ledger for the preparation and every execution/report job it creates. Reserve against that ledger transactionally before paid calls; a child job does not receive an independent fresh quota. Execution handoff binds the owner, mode, approved preparation revision and configuration to one idempotent dispatch record and a result backlink. Retries return that same execution identity. Persist Claim execution receipts server-side as well; a browser-held synchronous response cannot provide durable continuation. Account for the additional records in SQLite/Firestore transaction, indexing, size and cleanup tests before choosing the storage schema.

Reuse completed facts only with matching semantic and evidence identities. A reused current-data result is labeled with its original acquisition time; an explicit refresh changes the evidence revision. Never relabel an old receipt as freshly fetched.

Freeze an acquisition/vintage policy for the evidence revision before combining checks. If an answer arrives on another day, newly needed observations must satisfy that same policy, or the system must start a clearly identified refreshed evidence revision and invalidate affected dependents. Do not silently combine previously cached and newly revised observations as one consistent information set. If a common vintage cannot be acquired, disclose that limitation and withhold any comparison that requires it.

Do not copy every transcript, candidate list and previous result into one growing job document. Current completion/storage limits are roughly 650/700 KB. Define bounded records/references, ownership and cleanup before adding history; size-test the largest accepted workflow, including answers and failed attempts.

**Exit:** old/new read compatibility; overlapping predicates retain exact attribution; answer/revision/stale/cancel/expiry tests pass; budget continuity and size bounds hold; no UI state can pair old prose with new facts. First prove an ordinary one-question Claim lifecycle round trip with controlled fixtures before expanding Discussion. The real-provider grounding proof belongs to P3.

**Rollback:** disable new preparations for new requests; retain readers and existing evidence. Do not convert in-flight new sessions into legacy jobs or discard them.

## 8. P3 — Implement robust grounding and real input-page recovery

**Depends on:** P2, P1 interaction design, D04/D12 and a reviewed budget policy. Main surfaces: `ml/src/antagonist_ml/inference/`, API orchestration/extraction, contracts and workspace state.

### 8.1 Shared bounded interpretation

Use the experimental proposal's strongest ideas: one source-linked predicate inventory, production RAG metadata, bounded repair, focused Jev meaning/ownership review and deterministic compilation. Discussion classification and verification must consume the same reviewed predicates rather than independently inventing incompatible spans.

The planner proposes meanings, not truth. It receives original text, source/reply context and actual retrieved definitions, never FRED observation values or expected answers. Validate source spans, quantities/units, dates, definitions, ownership, coverage and supported operations in code. Low-confidence or contradictory interpretation stays unresolved. A clearly stated false claim must still reach deterministic verification.

Initially allow one bounded retrieval expansion for each affected source and a bounded repair round. Exact IDs and definitions remain protected; broad economic similarity is not permission to substitute a different metric. Cap candidate count and total prompt bytes/tokens; retain a visible retrieval-limit issue when the required definition cannot fit.

Distinguish missing context, ambiguous measure, unsupported operation, extraction/coverage error, absent observations, provider error and budget/deadline failure. Each needs its own recovery action. Do not weaken the existing confidence threshold merely to make more claims produce verdicts; evaluate confidence/coverage calibration separately.

### 8.2 Clarify and continue

Prepare before numerical acquisition wherever possible. Ask only answerable questions tied to specific fields. Interpret deterministic choices directly; use another model call only when the changed context requires review. Cross-participant suggestions remain suggestions until the user confirms them. Preserve dates already explicit in the original claim.

On readiness, compile into the existing factual executor and persist results as they complete. A later failure must not discard earlier useful facts. Test preservation through the actual worker/repository commit path, including its deadline margin, not just a returned Python list. Waiting for another answer must not leave a paid task running.

Implement selective invalidation/reuse from P2. A temporary edit-and-new-run implementation can be an internal checkpoint, but must not be presented as the completed continuation feature or as avoiding repeated work.

### 8.3 Numerical capability work

First preserve and verify the existing level, comparison, percentage-change and year-over-year operations, including compound/shared-span statements. Then add a **separate bounded range-comparison slice** for ordinary “highest/lowest since” claims. This belongs in the full target because otherwise the original headline remains only partly handled.

For the range slice, define comparison start/end, whether boundaries are included, level versus transformed rate, ties versus strict records, required observation coverage and vintage policy. Compute the declared transformed series over the entire comparison interval; never substitute its endpoints. Missing months or unresolved range semantics must withhold that result rather than imply a false claim. Export the exact observations/calculation and add generated-type/runtime-guard support.

The release must state which operators are supported. If time forces a candidate without the range slice, keep its predicate visible as unsupported and identify that candidate as incomplete against the full headline requirement. Annualization, path claims and original-release revision comparison each need their own operator/evidence work; they are not silently covered by this addition.

**Exit:** real production-path Claim clarification succeeds for the headline's answerable fields and at least one materially different example; compound predicates survive; false facts can be refuted; unresolved and unsupported states remain distinct; unrelated completed checks survive revisions and failures; Discussion legacy behavior regresses cleanly. Range capability passes its own tests before advertised support.

**Rollback:** return new requests to the prior preparation/grounding mode while retaining versioned results. Never silently change interpretation mode midway through a session.

## 9. P4 — Integrate pasted discussions, target selection and noise summaries

**Depends on:** P2/P3 and D05/D06/D11. Parser experimentation can begin earlier, but production binding depends on stable source identities.

Implement raw-text import as a **draft**, with original offsets and a reversible normalization map. Prefer deterministic parsing for obvious formats; a bounded model call may propose ambiguous boundaries. Require review of uncertain authors/replies. Use “Unknown participant” when needed rather than guessing an identity. Splitting/merging comments must invalidate affected bindings, and quoted text must not become the quoting speaker's own assertion.

Give raw paste its own pre-provider byte/token and preview-source bounds; the five-source analysis limit cannot protect a parser that receives an arbitrarily large thread before selection. Proposed starting input ceilings are 16,000 characters and 4,000 estimated tokens, with at most 50 preview sources, subject to transport/size validation. Reject an over-limit paste with a precise explanation before a paid call; if parsing reveals too many sources, ask for a smaller excerpt rather than silently dropping the rest. These import limits do not raise the existing analyzed-source/token allowance.

Display every parsed source and the current analysis limit. Initially preserve the existing five-source and token budgets; require explicit source selection when exceeded, retaining an excluded/not-analyzed inventory. Selection is a bounded sample, not an automatically representative sample. Raising the ceiling is a separate acceptance/budget/storage change.

Introduce the independent comparison target from P2. Recompute stance against that target; preserve reply-level context. If the user chooses factual-only review, the contract must explicitly represent cases as **not requested**, not failed generation. Update terminal-completion rules accordingly instead of producing empty artificial roles just to satisfy `completed`.

Build the composition overview from typed classifications: analyzed comments, factual-content comments, opinions, inflammatory comments by stance, and mixed/neutral/unclear cases. The main post is displayed separately by default. Categories overlap; unknown classifications remain unknown. Clicking a count filters the underlying comments. Inflammatory content never changes a numerical verdict.

Preserve all selected contributions in evidence and agents, including non-economic context, opinions, questions and reactions. Numerical verification stays within supported economic scope. Test a normative target and replies disputing different propositions; two-sided framing must not erase those differences.

**Exit:** an ordinary pasted conversation reaches the same attributed checks as its reviewed structured equivalent; import corrections and target changes invalidate exactly the appropriate work; over-limit input is never silently truncated; no-target factual-only analysis completes honestly; composition counts reconcile to their stated denominators.

**Rollback:** retain reviewed structured entry as an alternative; disable automatic draft parsing without disabling factual analysis. Old submissions retain their original source/target model.

## 10. P5 — Make generated explanations concise, useful and faithful

**Depends on:** stable P2 evidence contract, P3 results and P4 target semantics. P1 can already reorder panels; this phase changes what the agents produce.

### Discussion roles first

Keep support and oppose on the same complete frozen evidence. Keep the arbiter dependent on both accepted cases plus original evidence. Shorten the **output contract**, not just the CSS: each role gets one distinct concise explanation and its essential limitation. Complete source coverage can be a structured coverage ledger/detail view rather than requiring every source to be narrated twice in global summary and conclusion.

The supporting case explains the strongest defensible support and its weakness. The opposing case explains the strongest objection and whether its premises hold. The arbiter identifies established facts, substantive disagreement and what cannot be concluded. Replace unexplained series IDs and “Participant c1” with human labels and measure names in visible text; preserve technical IDs in inspection.

Do not mechanically truncate prose. Enforce bounded structure, then evaluate the proposed sentence/word targets. A technically correct but repetitive or uninformative answer fails product acceptance even when its JSON validates.

### Meaning and authority checks

Keep existing schema, ownership, citation and numerical checks. Render factual status and quantities from typed evidence wherever possible instead of asking the model to recreate them. Require citations for substantive narrative units and source-local coverage. Add adversarial regressions for negation reversal, swapped speakers, changed periods, borrowed corroboration, values called failed facts, forced balance and causal upgrades.

The audit's correctly cited semantic reversal must enter the release suite together with new paraphrases, so the solution is not a string patch for one sentence. Proposed automated checks may withhold known contradictions; no finite regex or second LLM can certify all meaning. `semantic_status` must describe the actual check/review performed, not turn `completed` into a guarantee.

An independent model critic is an **experiment**, only promoted if it catches additional failures without unacceptable false rejection, cost or latency. Do not automatically add a critique/repair loop. Independent human review of the declared release examples remains necessary for a semantic acceptance claim.

If a role is rejected or unavailable, retain facts and the accepted case, identify the missing report, and withhold the normal arbiter path. Do not show unavailable arbiter text as a final verdict. Summaries must remain inspectable when facts are partial.

### Claim assessment

After the Discussion evidence/output contract is validated, add the small Claim-specific task using the same bounded generation infrastructure. It receives the factual checks, gates, optional statistical context and unresolved issues—not invented support/opposition cases. Aim for two sentences: what the checks establish, then the important limitation or relationship conclusion that remains unavailable.

The generated assessment is interpretation of recorded evidence, not a new verdict. On failure, show a deterministic factual-status summary and a clear assessment-unavailable state. Rename the final step **Assessment** under D02. It cannot overwrite a fact or claim that ERE established causality.

**Exit:** concise outputs pass the semantic/error suite and Harel's readability walkthrough; all numerical/attribution claims resolve to the correct evidence; stale revisions never render; both modes have useful terminal/partial experiences. Record failures and denominators, not just completed-role counts.

**Rollback:** disable new synthesis for new runs or use the explicit factual summary fallback. Retain facts and old report readers.

## 11. P6 — Validate ERE and reranking as separate improvements

### ERE: fix capability use before expanding statistical claims

First confirm the deployed API/worker flag, ERE revision and on-demand capability after authentication. The observed PCE/INDPRO rejection matches the frozen profile; it is not a low-correlation result. Test the broader route with actual PCE/INDPRO data and the real service before enabling it. Deploy a compatible ERE service before the API selects it; test API and Discussion worker configuration consistently.

Verify calendar/frequency, transformations, control-series deduplication, minimum history, vintage, fitting window and timeout behavior. The claim's March–April window is distinct from the longer model history. Current facts must stay unchanged whether ERE succeeds, is ineligible or fails.

Initially explain the actual output: whether a predictor block was retained in the declared in-sample model and its diagnostics. `assessment_status=not_assessed` cannot become “relationship proven.” ADF 0.05 is not a correlation cutoff, and predictor exclusion is not evidence that all association is absent.

For Harel's requested signed association, the proposed first research candidate is a separately labeled **descriptive linear-association panel** on a prespecified historical window and meaningful transformations. Decide the pair, lag, missingness policy and time-dependence-aware uncertainty method before evaluating results. Report the estimate and uncertainty; avoid an arbitrary weak/moderate/strong threshold. If uncertainty spans zero, say there is no clear signed estimate under that analysis, not that independence was proven. Differencing/transforming the series changes the question and must be visible. Insufficient data or unvalidated assumptions withhold the label.

This candidate is not yet an accepted method. Compare its usefulness with an ARDL-derived signed summary in experiments; choose the estimand before extending contracts. Neither may imply causality or a mechanism within the submitted two-month period. A request for raw-level correlation should not silently use transformed changes.

Retain the [dynamic-modeling research plan](ERE_DYNAMIC_MODELING_PLAN.md) for matched walk-forward forecast evaluation and the mortgage/Treasury adjustment study. It requires frozen development/audit partitions, appropriate information timing/vintages, baseline comparisons, failure coverage and uncertainty reporting. Do not claim improved forecasting before those experiments support it; negative results are reportable outcomes. Serve an evaluated versioned report only after scientific and software acceptance.

### Reranker: repair, compare, then promote

Resolve the v2/v3 document-format mismatch by identifying the actual compatible artifact/representation pair. Re-export or retrain/evaluate when required; never relabel the manifest to suppress validation. Check actual weights, hashes, catalog fingerprint, tokenizer/model revisions and the final serving image.

Run base, shadow and active configurations on the same frozen input/evidence conditions. Measure candidate recall and ordering, correct metric interpretation, incorrect confident selection, abstention, final factual outcomes, latency and failures. Preserve exact-ID/reviewed-alias priority. A better ranking metric does not compensate for more wrong grounded claims.

Choose promotion criteria on development data, freeze them, then evaluate separate cases. Show paired results and uncertainty where the sample supports it; do not select a favorable subset after seeing failures. Test unavailable/busy/error fallback and confirm that no ranking score is displayed as a truth probability.

Promote with pinned image/manifest/model identities, through shadow then bounded active use. Include the reranker/retrieval policy in preparation/execution provenance and compatibility. Its failure remains optional and visible. Harel's additional reranker ideas stay in D14 until described.

**Exit:** actual service/checkpoint succeeds through production paths; optional failure preserves facts; evaluated improvements and limitations are recorded. ERE signed/forecast extensions have distinct scientific gates. Neither model switch is bundled invisibly into the grounding release.

## 12. P7 — Improve speed after correctness and output design stabilize

Measure current complete tasks first: preparation, each source's verification, provider duration, queue/dispatch gaps, support/oppose/arbiter duration, total time, time to first useful evidence, token use, budget failures and cancellation latency. Separate cold and warm runs and report sample sizes; use percentiles only with adequate observations. Historical generation dominance is a lead, not a current cloud benchmark.

Optimize unnecessary work before changing concurrency: reduce duplicate extraction through the shared inventory, shorten output, reuse valid factual receipts, and fix observed dispatch/retry gaps. Re-measure. Do not hide waiting behind a smoother animation.

Then compare bounded alternatives independently:

1. Support and oppose concurrently over the same immutable evidence; arbiter waits for both.
2. Eligible source verification concurrently, after reviewed preparation/classification dependencies are satisfied.

The current job has one active lease. Both options require a real scheduler/ownership change: per-task leases or an explicitly bounded coordinated stage, atomic aggregate reservations, revision-safe merges, cancellation propagation, duplicate-delivery handling and a deterministic assembly barrier. Do not run uncontrolled threads inside the current single-lease protocol. Respect Jev's process-local capacity and shared service quotas across jobs.

Start with a small configurable bound, proposed two parallel independent tasks, and keep the sequential reference path. Concurrency must improve measured end-to-end latency without increasing critical errors, lost facts, unbounded costs or unacceptable rate-limit failures. Freeze the acceptable cost/latency tradeoff after baseline measurement with Harel; no speedup is promised now.

**Exit:** fault tests for duplicate delivery, worker death, stale lease, timeout, budget contention and cancellation pass; evidence/usage are consistent; sequential-versus-parallel comparison supports promotion.

**Rollback:** set concurrency to one for new compatible work; drain or safely finish already-owned tasks. A runtime setting change must not let old tasks commit under a different policy unnoticed.

## 13. Cross-cutting budgets, storage and failure handling

The existing Discussion policy allows three generation calls, already needed for its roles. Adding parser/planner/critic calls without a revised policy would starve later work. The older five-call proposal only covered two planning calls plus three reports.

Proposed initial **maximum call slots per owned session, across all revisions**:

| Purpose | Claim | Discussion |
|---|---:|---:|
| Initial interpretation plus one repair | 2 | 2 |
| Optional draft import | 0 | 1 |
| At most two answer-driven replanning calls | 2 | 2 |
| Final interpretation roles | 1 | 3 |
| Core ceiling | 5 | 8 |
| Optional one complete reassessment after a later evidence revision | 1 | 3 |
| Ceiling including that explicitly admitted reassessment | 6 | 11 |

These are proposed ceilings, not calls to spend automatically. Deterministically applying an answer consumes no model call; unused repair slots stay unused. The core ceiling covers one final report set. A later edit invalidates stale prose immediately; regenerate only if the optional reassessment has been explicitly admitted and the complete required set can be reserved. Otherwise preserve updated facts with an assessment-unavailable state. Permit at most one such reassessment under this proposed session policy. A separately evaluated critic would require another explicitly reserved slot and a new reviewed policy. New source selection or repeated editing cannot obtain free allowances by creating child revisions.

Reserve sufficient report capacity before admitting optional preparation work. Enforce aggregate input/output tokens, Jev/FRED requests, transport deadlines, daily admission and financial validation budgets as well as call counts. A proposed initial output allocation is up to 4,096 tokens per planning call, 2,048 for import and 2,048 per final role; validate sufficiency against real contracts. Do not silently raise existing total-token or daily limits to make this fit. If projected work cannot fit, shorten scope or return an explicit partial outcome before incurring work that cannot finish.

Cap clarification at two model-assisted rounds initially, with deterministic answers still bounded by input/session limits. After that, offer precise editing, partial review or a deliberate new analysis under normal admission; no recursive agent loop. Human waiting time must not consume a worker lease. Expired sessions cannot be revived by replaying a stale answer.

Log stage timing, model/prompt/schema identity, retrieval mode, error category and usage without credentials or unnecessary conversation text. Keep owner-only detailed evidence inspectable. Uncertain provider calls retain reservations; cancellation stops future paid work and rejects stale completion.

## 14. Acceptance matrix and QA strategy

Use existing tests and meaningful additions. Do not rewrite the suite or create implementation-mirroring tests for cosmetic edits. The November 30 passing tests are a baseline, not proof that future changes work.

| ID | Scenario | Required result | Main phase |
|---|---|---|---|
| A01 | New user and editable examples | Economic scope is clear; example load makes no paid request; desktop flow is understandable. | P1 |
| A02 | Original inflation headline | Specific missing-field questions on input; both predicates retained; answered supported operations execute; range support/absence is explicit. | P3 |
| A03 | A materially different ambiguous claim | Same recovery mechanism works without a headline-specific branch. | P3 |
| A04 | Compound change plus level using shared words | Both predicates checked independently with exact attribution. | P2/P3 |
| A05 | One clarified field after completed checks | Only dependent work invalidates; reused receipts keep original identity; no stale report. | P2/P3 |
| A06 | Unknown answer, unsupported operation, missing data and provider failure | Distinct explanations/actions; deliberate partial-review path; no fabricated fact or repeated impossible question. | P3 |
| A07 | False required premise and true conclusion | Gate fails as stated; true conclusion and unrelated claims retain their own results. | P3 |
| A08 | PCE → INDPRO and eligible CPI → UNRATE | Independent facts preserved; actual eligible ERE path tested; model failure does not change them. | P6 |
| A09 | Pasted quotes, replies and ambiguous authors | Reviewable source reconstruction; quoting/rejecting a claim does not assert it. | P4 |
| A10 | Too many/too-long comments | No silent truncation; analyzed and excluded scope explicit before work. | P4 |
| A11 | Missing or changed comparison target; normative target | No invented speaker/camps; target-relative stance changes correctly; factual-only completion works. | P4 |
| A12 | Mixed opinion, factual premise and inflammatory language | Overlapping counts reconcile; classification does not alter truth; denominator clear. | P4 |
| A13 | Concise reports with negation reversal and new adversarial paraphrases | Critical source/evidence distortions rejected or withheld by the declared acceptance procedure; readability reviewed. | P5 |
| A14 | Source citation versus checked-data citation | Human labels and correct drawers; original assertion is not presented as verification. | P1/P5 |
| A15 | One role fails or output is truncated | Facts remain; incomplete case/arbiter state honest; no fabricated final assessment. | P5 |
| A16 | Reranker off/shadow/active, real weights and fallback | Intended ordering policy; compatibility enforced; grounded factual quality and latency compared. | P6 |
| A17 | Mode switch, refresh, cancel, stale answer and duplicate submit | Ownership/revision preserved; no duplicate application-authorized work or mixed results; uncertain provider attempts remain accounted for and are not blindly replayed. | P2–P5 |
| A18 | Worker crash, expired lease and budget exhausted after a completed fact | Prior committed evidence survives; uncertain calls are not blindly replayed. | P2/P7 |
| A19 | Parallel source/role completion and cancellation | Atomic budgets and correct assembly; arbiter never reads mismatched revisions. | P7 |
| A20 | Old browser/new API, old jobs/new worker and rollback | Supported compatibility path or explicit stop; no silent migration. | P2/P8 |
| A21 | Keyboard/focus, long prose, reduced motion and narrow screen | Accessible questions/import review; no overflow; arbiter order and evidence access preserved. | P1/P8 |
| A22 | Clean configured local startup and authentic API-to-browser demo | Locked services run through documented command; real evidence distinguished from fixtures. | P8 |

Validation layers:

- **Deterministic/contracts:** calculations, source spans/ownership, ranges, gates, new statuses, serialization, revision/invalidation, old readers and cumulative budgets.
- **Browser:** all visible states, actual navigation and error recovery, long recorded prose and responsive screenshots. Fixture checks are labeled as such.
- **Real artifacts:** actual checkpoint loading and final serving-image builds, not only mocked reranker scores or test images. Run the on-demand ERE path separately from frozen-service tests.
- **Real providers:** declared bounded batches through production retrieval, Jev, FRED and configured generation. Save inputs, receipts, versions, failures, usage and rendered outcomes. Do not overwrite experiment evidence.
- **Semantic/product review:** assess every concise sentence in the release set against original sources and trusted results, plus readability and ability to find evidence. Apply D13 with explicit denominators.
- **Release:** exact candidate CI, relevant component checks, local/container startup, compatibility and optional hosted smoke/rollback.

The ten experimental discussions are development regressions. Keep separate fresh inputs for acceptance. The existing [40-case candidate](../../../../golden_dataset/discussions/acceptance-v1/README.md) has its own independent-review protocol; do not use its answers for tuning and still call it untouched. Harel alone reviews this plan and product audit. A claim of completing that separate benchmark must satisfy its protocol or explicitly describe a revised evaluation scope.

## 15. P8 — Release compatibility, rollback and documentation

**Main merges can deploy.** The current [API](../../../../.github/workflows/deploy-api.yml) and [web](../../../../.github/workflows/deploy-web.yml) workflows run independently, and [the shared deployment workflow](../../../../.github/workflows/_pulumi-up.yml) does not wait for the complete Tests workflow. Therefore publication and hosted mutation are not reliably separate actions in the current setup.

Before the first runtime-changing merge, choose a reviewed release mechanism: make deployment consume a successful exact-candidate test result with controlled promotion, or deliberately coordinate the existing automatic workflows with an explicit maintenance/compatibility window. The preferred default is a tested immutable candidate with deliberate promotion. Do not assume feature flags alone make schema changes safe.

Recommended compatibility sequence:

Before **every** API/worker deployment that changes the runtime fingerprint—including an additive reader-only backend release—stop new admission and drain active jobs, or provide a tested way for their pinned old workers to finish. Frontend read compatibility does not make an old job compatible with new Python source. Do not invent a fingerprint bypass to avoid this control. Inactive preparations from the old implementation require a verified migration/revalidation path or an explicit restart with their previous evidence retained.

1. Add readers/guards able to read retained old and proposed new responses while producers still emit the old format.
2. Release compatible API/worker/session support with new functionality disabled; verify actual capabilities and identities.
3. Release the frontend that can use the new capability. Enable new writers/flows only after all required consumers support them.
4. For changes that cannot coexist, stop new admissions, drain or preserve current work on its pinned worker, then switch the coordinated set. Record the interruption honestly.

The runtime fingerprint currently covers API/ML/contracts source and configuration. Even a prompt edit can invalidate unfinished jobs. Test that behavior; never promise arbitrary in-flight continuation after a deployment. Include new preparation, target, budget, retrieval and report policies in identity. Retain bounded readers until old retained records expire or an explicit migration is tested.

For each candidate record: commit SHA, API/worker image digests, frontend build/release, contracts, model/manifest/document-policy identities, flags, environment, tests, representative provider receipts and known limitations. Validate rollback before claiming operational readiness.

Rollback is per feature: stop new preparation sessions, return reranking to off, disable on-demand ERE, or disable generated reports while retaining factual results. Preserve storage and readable historical revisions. Restore tested tracked artifacts/settings; do not delete the database/queue or make laptop-only edits that the next automatic deployment overwrites. Stop/drain incompatible work before changing its execution policy.

Update current architecture, flow, API/contract and component guides with implemented behavior only. Update screenshots and design/test documentation to match the candidate. Keep dated audit and experiment records unchanged. Cloud authentication, ownership isolation, task delivery/recovery and actual deployed capability require fresh hosted checks if that candidate is promoted; local mocks are insufficient.

## 16. Planned extensions that remain visible in the roadmap

These items are addressed here rather than silently dropped. Their placement after the core candidate is **a proposed cutoff choice under D01/D05/D09/D10**, not an approved deferral.

| Workstream | Concrete next work and dependency | Completion evidence |
|---|---|---|
| Screenshot/OCR intake | After P4, convert an image into the same reviewed draft/source contract; preserve image coordinates/crops and text uncertainty; require correction of uncertain authors/quotes. Define supported image formats/limits and retention. | Image-to-reviewed-source cases with OCR errors; no invented text or attribution; same downstream checks as confirmed text. |
| Genuine account history | After P2, add owner-scoped list/retrieval, stable titles, status/revision, expiry and deletion behavior; decide seven-day versus longer retention and cross-device scope. Do not persist raw conversations in browser storage by default. | Two-user isolation, refresh/device resumption, expired/deleted items and clear user controls. |
| Larger/multiple-topic discussions | After P4/P7, select or cluster multiple targets, retain cross-target stance and source coverage, and measure higher source/token/document limits. | Multiple disputes represented without forcing one binary axis; bounded usage and correct per-target evidence. |
| Signed statistical association | P6 research, explicit estimand/transform/lag/window/uncertainty, new contract only after evaluation. | Reproducible estimates and honest insufficient/inconclusive results; no causal upgrade. |
| Dynamic forecasting / adjustment research | Follow the preserved ERE plan, independently of frontend completion. | Matched temporal evaluation, failures/coverage, uncertainty and scientific interpretation; no performance claim based on in-sample selection. |
| Additional numerical operators/vintages | After P3, specify each calculation and information-set policy; do not infer an original release from current revised observations. | Operator-specific evidence and false/ambiguous/missing-data controls. |
| Additional reranker uses | Await D14, then define the task, labels, baseline and evaluation before architecture. | No completion claim until Harel supplies the intended use and it is evaluated. |

## 17. Milestone feasibility, work allocation and stop rules

The official MS4 page, checked November 30, gives **December 1, 2026, 10 PM Eastern** for the `milestone4` branch/full-hash Canvas submission: **December 2, 5 AM in Israel**. It asks for design/flow/API documentation, an integrated containerized local application, CI and tests, at least 50% API/backend coverage, test documentation, and a 15-minute presentation with Q&A. Full cloud rollout/scaling belongs to MS5. [Official MS4 requirements](https://harvard-iacs.github.io/2026-AC215/milestone4/)

That leaves little time. The entire roadmap cannot responsibly be promised before that deadline. The earlier estimate of one focused day for bounded grounding did not include durable clarification, thread import, revised target semantics, new report contracts, statistical research and concurrent scheduling. This plan does not inherit that estimate.

Recommended candidate boundaries for Harel to choose:

| Candidate | Coherent contents | Explicit remaining gaps |
|---|---|---|
| C1 — Immediate product/readiness improvement | P0, P1 changes supported by existing contracts, truthful ERE/error/citation copy, working examples, relevant QA and submission package. | Does not satisfy robust clarification, thread import, new Claim assessment or all audit goals. Must not be described as the finished roadmap. |
| C2 — Core product recovery | P2–P5, including a real Claim clarification slice, safe Discussion intake/targeting, preserved facts and concise faithful reports; P6 truthfulness/failure behavior. | Optional statistical expansion, artifact promotion and concurrency remain gated. Range support is explicit, not implied if omitted. |
| C3 — Validated model/performance extensions | Accepted P6/P7 features and selected section-16 extensions, each independently tested. | Broader research/generalization requires its own evidence. |

C1 is not exempt from report-quality review because its generation code is unchanged. Its displayed generated prose must pass the declared bounded semantic review, or it must offer an honest factual-only/report-unavailable experience under an explicitly accepted scope. A polished screen does not resolve the audit's semantic-authority risk.

If available time only supports C1, freeze that candidate and record C2/C3 as unfinished work. Do not claim C1 addresses every concern merely because the plan maps every concern. If Harel requires C2 for the submission, decide which other work to defer or whether to discuss scope/timing with the course staff; no extension or exception is assumed.

Use checkpoints rather than optimistic dates: review the UI/contract sketch first; prove one real clarification slice before broad integration; prove a complete mixed discussion before expanding models or concurrency; reserve the final working block for validation, packaging and rehearsal. Estimate remaining effort after each checkpoint using observed work and confirmed availability.

Stop expansion and return to the last passing candidate if source ownership is uncertain, old/new results mix, budgets can reset, completed facts are lost, build/runtime compatibility is unresolved, or critical semantic errors persist. Do not trade these invariants for more supported examples.

The [team map](../../../team/README.md) records cloud/operations with Pam and shared application/model/contracts/frontend work with Harel and Martin. For this plan, leads and reviewers are **to be assigned**, not presumed available. A useful split is frontend/content, shared contracts/grounding/jobs, and artifact/release/evaluation work. One person owns integration for each shared interface; others consume a frozen reviewed contract. No second audit or team meeting is a prerequisite to Harel reviewing this proposal.

Submission preparation runs alongside implementation: reconcile design/sequence/data-flow/API diagrams, preserve real demo evidence, document testing/limits and prepare explanations of all components. At freeze, run the selected candidate's checks, create the submission identity from that tested code, verify the full hash and record actual Canvas submission separately. Do not submit or merge as part of this planning task.

## 18. Traceability: every audit observation

The table maps intent to work and evidence; a row is not marked complete merely because it has a phase.

| Observation | Required response | Planned work / verification |
|---|---|---|
| MS4-01 | Product-quality UI | P1 hierarchy and full-state preview; A01/A21 |
| MS4-02 | Discussion understanding and confirmation-bias motivation | Section 1; P4/P5; no unmeasured bias-reduction claim |
| MS4-03 | Paste/screenshot acquisition vision | P4 paste; section 16 OCR with review/provenance; D05 |
| MS4-04 | Economic scope, extensible product | Section 1 and P1 copy; preserve unsupported non-economic context |
| MS4-05 | Both cases and arbiter without forced winner | P5 evidence authority and semantic review; A13/A15 |
| MS4-06 | Frontend first, verify existing behavior | P1 before functional integration; staged candidate C1 |
| MS4-07 | Redundant homepage explanation | P1 compact header and lower explanation; A01 |
| MS4-08 | Claim example loading | P1 explicit editable action; A01 |
| MS4-09 | Easy clarification | P2/P3 typed continuation; A02/A03/A05/A06 |
| MS4-10 | Whole-thread paste | P4 reviewed import and bounded scope; A09/A10 |
| MS4-11 | Reference date/time-zone meaning and placement | P1 contextual controls; P3 preserves temporal semantics |
| MS4-12 | Left navigation/history | D10; P1 active navigation; section 16 genuine history |
| MS4-13 | Keep clean white design | P1 visual constraint; A21 |
| MS4-14 | Remove Claim evidence map | P1 removal with retained relationship inspection; A14 |
| MS4-15 | Clarify on input before advancing | P3 flow and D04 explicit partial-review exception; A02/A06 |
| MS4-16 | Short Claim assessment | D02/D08 and P5 after Discussion output design |
| MS4-17 | Understand active agents deeply | Findings F07 baseline; P5 evidence/prompt/output changes and semantic gates |
| MS4-18 | Preserve independent factual checks | P2/P3 invariants; A04/A07/A08 |
| MS4-19 | PCE/INDPRO ERE refusal | P6 actual profile/service validation; A08 |
| MS4-20 | Empty Claim final step | P5 useful assessment/fallback; no Discussion-only notice |
| MS4-21 | Separate APIs with shared verifier | P2 separate preparation families and existing entry points; A17/A20 |
| MS4-22 | Gate on failed required facts | P3 preserves precise gate meaning; A07 |
| MS4-23 | Positive/negative/no-association information | D09/P6 separate evaluated estimand; no invented threshold |
| MS4-24 | Per-comment pipeline, two cases, arbiter | P3/P4 shared predicates; P5 frozen complete evidence |
| MS4-25 | No clear main argument | D06 target object/factual-only mode; A11 |
| MS4-26 | Opinion/inflammatory/stance overview | D11 and P4 overlapping counts with sample denominator; A12 |
| MS4-27 | Manual Discussion input friction | P4 paste-first reviewed input; structured fallback retained |
| MS4-28 | Parallel computation and slow flow | P7 measurement, bounded scheduling and fault tests; A19 |
| MS4-29 | Confusing processing UI | P1 progress language; P2/P3 state semantics; A06/A17 |
| MS4-30 | Overwhelming evidence page | D03/P1 visibility table, P4 coverage/composition; readability walkthrough |
| MS4-31 | Arbiter at top | P1 presentation order, P5 dependency preserved; A21 |
| MS4-32 | Concise informative agent prose | D07/P5 output contract and human semantic/readability review |
| MS4-33 | Unclear sources/citations | P1 labels and P5 source-versus-check authority; A14 |
| MS4-34 | Evidence/Perspectives duplication | D03; distinct screen jobs and single concise role explanation |
| MS4-35 | Agent inputs/prompts/outputs, now-versus-later | P5 plus candidate boundaries; all changes remain proposed |
| MS4-36 | Actual reranker effect | P0 artifact diagnosis, P6 controlled end-to-end comparison; A16 |
| MS4-37 | Future reranker ideas | D14/section 16 reserved explicitly; no invented implementation |
| MS4-38 | QA/bugfix investigation, then reviewed plan | Sections 14–17; findings preserved; no implementation during planning |

**Review outcome to record later:** Harel's accepted/revised decisions, selected candidate, available implementers and release constraints. Until then, this file is a complete proposal, not an approved task allocation or evidence that any feature has shipped.
