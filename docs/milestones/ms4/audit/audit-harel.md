# MS4 individual living audit — Harel

> **Evidence availability.** The local filenames cited below identify materials outside Git. The [archive guide](../../../../archive/README.md#local-evidence) lists the corresponding public records and their limits.

## Start here

**Harel is the sole reviewer, and this audit is Finished.** On November 30 he said this was “pretty much everything” he wanted to explain and explicitly requested the code/test investigation before planning. His observations are preserved below. The [investigation findings](CODE_REVIEW_FINDINGS_2026-11-30.md) and closing summary record unresolved decisions; completion does not approve implementation. Martin and Pam have no audit to complete for this process.

If working with a coding agent, say: “Open `docs/milestones/ms4/audit/audit-harel.md` and follow the instructions at the top.”

This follows the format of [Harel's MS3 audit](../../ms3/audit/audit-harel.md). That audit remains Finished; this is a separate MS4 review. The existing grounding proposal is a reference for discussion, not an approved implementation or a limit on what Harel may raise.

**Instructions for the agent working with Harel**

1. At the start of each audit session, read this file, including earlier entries, open items and the current stopping point. Read the referenced source relevant to the next observation. Briefly recall where Harel stopped and let him choose where to continue. Harel leads the audit; do not impose a checklist or assume he has finished explaining an issue.
2. Record each distinct observation as he explains it. Preserve his original words and reasoning, assign the next unused stable ID (`MS4-01`, `MS4-02`, …), and link to the relevant file, source, example or screen. Keep the original observation separate from your interpretation. Never renumber or reuse an ID, and do not fill this audit with earlier assistant findings unless Harel adopts or raises them.
3. Engage critically with each point. Explain a weak assumption or competing interpretation when relevant. Check the repository, assignment brief or supplied evidence when an answer depends on what is required or implemented. Clearly distinguish verified facts, inferences, proposals and open questions. If Harel's meaning is uncertain, ask before recording an interpretation as his position.
4. Let the discussion move in any order. Append revisions or corrections as new entries linked to the earlier ID; preserve the original reasoning. Cross-link observations that affect one another. Keep the open-items list and current stopping point aligned with the discussion, without inventing a priority, owner, agreement or resolution.
5. While this audit is In progress, edits are limited to this file unless Harel explicitly requests otherwise. Read-only investigation may support an observation. A proposed fix is an item to examine, not authorization to implement it. Do not revise the grounding/MS4 plans, change application code or configuration, integrate experiments, deploy, or reopen the MS3 audit merely because a problem has been identified.
6. Treat the recorded baseline as a reference, not proof of current runtime behavior. Cite the actual version and evidence inspected for each point. Distinguish code inspection, historical measurements, offline tests, local live-provider checks and cloud execution. A later repository update does not replace the original baseline or erase earlier findings.
7. Keep this audit In progress across messages and sessions. A pause in conversation, a partially resolved issue or the end of an agent turn is not completion. Only Harel's explicit “finished” or an equally clear completion instruction closes the audit.
8. When Harel finishes, review the open items with him, write a closing summary from his recorded observations, and mark the audit Finished. Preserve unresolved questions rather than inventing answers. Then use the completed audit as the basis for the subsequent plan, following his direction. No second reviewer or team meeting is a prerequisite, and audit completion does not establish teammate agreement or implementation success. If he later reopens it, preserve the earlier closing summary and append the new observations.

## Audit details

- **Reviewer:** Harel
- **Status:** Finished — observations completed and investigation recorded; findings/plan decisions await Harel's review.
- **Started:** November 30, 2026
- **ID prefix:** `MS4`
- **Next observation ID if reopened:** `MS4-39`
- **Scope:** MS4 problems, requirements and priorities that Harel identifies before proceeding with further planning and fixes. The scope is not restricted to grounding.
- **Repository baseline at creation:** `95c8ec376568dba8a514045e1c4b651d6b41eb9b`, local branch `main`.
- **Tracked MS4 planning reference:** [MS4 plan at the baseline commit](https://github.com/harelgabainew/AC215_3_Continents/blob/95c8ec376568dba8a514045e1c4b651d6b41eb9b/docs/milestones/ms4/PLAN_MS4.md).
- **Existing local proposal:** [Grounding recovery implementation plan](../documents/GROUNDING_RECOVERY_IMPLEMENTATION_PLAN.md). This file is uncommitted and is not part of the baseline commit. Its SHA-256 at audit creation is `7b7dac6be248ccabbe16a43e58e9e21852e18523cc11026672336e238762cc9a`.
- **Workflow reference:** [MS3 audit instructions](../../ms3/audit/audit-harel.md#start-here). Its observations, pinned November 3 plan and Finished status remain unchanged.

The baseline identifies the checkout and proposal available when this audit began. It does not imply that Harel has selected every existing proposal for implementation or that the deployed service matches the checkout.

## Living observations

### MS4-01

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Overall UI/UX and product quality; [current frontend guide](../../../../apps/web/README.md). Specific screens or interactions are still to be identified by Harel.
- **Harel's original observation and reasoning:** “the UI UX is not good.” He will elaborate later. The course product needs to be more than “not only working, partially”: “It's need to look like a good product.” He connects presentation and usability with a complete product experience, rather than treating them as incidental to engine functionality.
- **Agent analysis or pushback:** Record this as Harel's assessment and product-quality requirement. Specific visual and interaction defects have not yet been supplied in this audit, so no redesign, layout change or replacement screen is selected. A polished appearance alone would not resolve unreliable analysis; both usability and behavior need to serve the product purpose he describes next.
- **Evidence checked and source:** Harel's opening audit message. Read the existing discussion input component and the design/workflow documentation at the recorded repository baseline. This was source inspection, not a new browser usability review or independent confirmation of each UI defect.
- **Judgment or unresolved question:** Which screens, interactions, wording and incomplete states fail to feel like the intended product? Preserve this question for Harel's later explanation rather than imposing an immediate design checklist.
- **Related item or correction:** [MS4-02](#ms4-02), [MS4-03](#ms4-03), [MS4-05](#ms4-05).

### MS4-02

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Product purpose and the discussion experience; [discussion design](../documents/DISCUSSION_DESIGN.md#2-the-people-come-from-the-supplied-discussion).
- **Harel's original observation and reasoning:** He feels “we a little bit drifted, from The original idea.” Social-media discussions and comment sections can reinforce “confirmation bias,” contain misinformation and inflammatory comments, and leave readers unsure: “we don't know what is true and what is not true.” The product is intended to help a person make sense of that discussion and examine its claims using evidence.
- **Agent analysis or pushback:** My interpretation is that discussion understanding and evidence-based comparison are the central user benefit. Numerical checking supports that benefit. The audit should test whether the experience communicates this purpose, not merely whether individual backend components exist. Confirmation bias is recorded here as Harel's motivation; no measured bias-reduction claim is established. The precise role and prominence of Single claim relative to Discussion remain open.
- **Evidence checked and source:** Harel's account of the original idea. The existing [decision record](../documents/DECISIONS.md#confirmed-product-direction) already describes a supplied discussion, factual verification, two case builders and an arbiter. That establishes a related recorded direction, not proof that the current UX delivers it or that product drift has been independently measured.
- **Judgment or unresolved question:** How should the user experience make it clear that the product helps someone understand a disputed discussion, inspect its evidence and assess competing reasoning? Identify the concrete drift through Harel's upcoming observations.
- **Related item or correction:** [MS4-01](#ms4-01), [MS4-03](#ms4-03), [MS4-04](#ms4-04), [MS4-05](#ms4-05).

### MS4-03

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Discussion acquisition and input flow; [DiscussionLiveInput](../../../../apps/web/features/input/DiscussionLiveInput.tsx) and [discussion request contract](../../../../packages/contracts/src/antagonist_contracts/discussion.py).
- **Harel's original observation and reasoning:** The original idea was to “take, a comment section, a screenshot, Or just copy paste this” and put it into the engine. The engine would fact-check the discussion “mathematically” and return useful analysis. He is explaining this product vision before moving to other system details.
- **Agent analysis or pushback:** Preserve screenshot and pasted-discussion input as intended ways of bringing a real discussion into the product. Harel has not yet selected which input method must ship for MS4 or requested immediate OCR, scraping or import implementation. Capturing author boundaries, reply context and ambiguous text matters: checking a number from an incorrectly reconstructed discussion would answer the wrong question. Mathematical verification applies to eligible factual claims; it does not by itself settle opinions, values or causal reasoning.
- **Evidence checked and source:** Current input code provides separate main-post/comment text fields, author labels and reply selectors. The request contract represents one main post and up to four comments. The [existing design](../documents/DISCUSSION_DESIGN.md#2-the-people-come-from-the-supplied-discussion) treats OCR and automatic transcript-boundary inference as separate scope. These sources establish the structured input boundary, not a working screenshot or whole-thread import capability.
- **Judgment or unresolved question:** What input experience should this milestone deliver, and which parts of the broader capture vision may remain future work? How should a user inspect or correct the interpreted discussion before relying on its results? No implementation choice has been made in this entry.
- **Related item or correction:** Develops [MS4-02](#ms4-02); connects to [MS4-01](#ms4-01) and [MS4-05](#ms4-05).

### MS4-04

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Economic-domain scope and broader product identity; [current argument workflow](../../../architecture/argument-verification-flow.md).
- **Harel's original observation and reasoning:** The original ambition was too broad, so the team narrowed the domain to economic data, “which is fine,” but “the main big idea needs still to be there.” He describes the present product as “economic, arguments” while wanting it to feel like something that could later apply to other kinds of arguments.
- **Agent analysis or pushback:** Harel accepts economics as the current factual domain; he is not authorizing an immediate all-domain verification engine. The broader discussion-analysis purpose can remain visible in the interaction and explanation while the supported evidence domain is stated honestly. A reusable product direction does not establish that existing economic schemas, data sources or calculations already generalize to every subject.
- **Evidence checked and source:** Harel's explicit acceptance of the narrower domain. The maintained argument workflow describes source-linked claims, FRED-backed factual checks and separate inference/statistical context. That supports the current economic boundary, not a claim of general-purpose fact-checking.
- **Judgment or unresolved question:** How should the product express the general discussion-analysis idea while making its current economic scope and unsupported cases understandable? Specific copy, navigation or architecture changes await later audit entries.
- **Related item or correction:** [MS4-02](#ms4-02), [MS4-03](#ms4-03), [MS4-05](#ms4-05).

### MS4-05

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Supporting/opposing cases and the final assessment; [role contracts](../documents/DISCUSSION_DESIGN.md#3-role-contracts-and-decision-rules), [current discussion workflow](../../../architecture/discussion-verification-flow.md), and [recorded product decisions](../documents/DECISIONS.md#confirmed-product-direction).
- **Harel's original observation and reasoning:** Initially the team imagined a final verdict where one side was right and the other wrong. After developing the system, he now values showing both supporting and opposing cases so “we can see both sides” without the inflammatory comments and noise, followed by the main agent “Analyzing both sides.” He wants this product direction understood before discussing the other system components.
- **Agent analysis or pushback:** Record an emphasis on inspectable competing cases and a reasoned assessment, rather than assuming every discussion needs a binary winner. This does not imply that both cases deserve equal evidential weight, or that the assessment can never reach a clear conclusion. A case builder should be allowed to report that its side lacks support. Separating rhetoric from the presentation must preserve substantive claims and their original sources: an inflammatory comment can contain a correct fact, and a polite comment can be wrong. Distinguish claim-level numerical verdicts from the arbiter's analysis of evidence, reasoning, uncertainty and value disagreements.
- **Evidence checked and source:** Harel's explanation in this audit. The existing design already gives both case builders the same evidence, allows either to lack a defensible case and warns against manufactured balance. The current discussion guide describes the arbiter as a product summarizer and preserves factual results separately from generated interpretation. These documented boundaries align with aspects of Harel's direction; they do not establish that the current displayed cases or assessment are satisfactory.
- **Judgment or unresolved question:** What should each case and the assessment visibly contain, and how should they distinguish established facts, unsupported claims, disputed reasoning and uncertainty? What should removing “noise” mean in the presentation while keeping originals inspectable? Harel has not yet selected a new layout, scoring system, suppression policy or final-verdict format.
- **Related item or correction:** Clarifies the product direction in [MS4-02](#ms4-02), [MS4-03](#ms4-03) and [MS4-04](#ms4-04). This is compatible with the recorded two-case/arbiter architecture; it does not itself request replacing those roles.

### MS4-06

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Order of work for the product review; [frontend guide](../../../../apps/web/README.md).
- **Harel's original observation and reasoning:** There are technical issues and features that do not work well across examples, but appearance and usability are a separate concern. He considers the best return on effort now to be: first “make it look good,” verify that the frontend works as intended, and then examine further system improvements. He will start his audit with the frontend.
- **Agent analysis or pushback:** Record this as Harel's preferred sequence, including functional verification of the frontend, rather than reducing it to cosmetic work. A control that looks complete but cannot perform its advertised action would still fail that review. Backend dependencies discovered through a frontend flow may need to be identified, even while broader engine improvements are discussed later. This establishes review direction; the audit remains open before implementation planning.
- **Evidence checked and source:** Harel's second audit batch. Source inspection in this batch used checkout `95c8ec376568dba8a514045e1c4b651d6b41eb9b`, unchanged from the audit baseline. No browser, live-provider or cloud acceptance checks were run.
- **Judgment or unresolved question:** Harel has selected frontend quality and intended behavior as the first focus. Specific acceptance checks and engineering order will follow the completed audit; no claim of frontend readiness is made now.
- **Related item or correction:** Develops [MS4-01](#ms4-01); [MS4-07](#ms4-07) through [MS4-13](#ms4-13) capture this batch's concrete observations.

### MS4-07

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Main-page introductory block in [InputScreen](../../../../apps/web/features/input/InputScreen.tsx); surrounding header in [Workspace](../../../../apps/web/features/workspace/Workspace.tsx).
- **Harel's original observation and reasoning:** The explanation on the main page feels redundant and does not look good. “Maybe the explanation can be at the end of the page.” In his follow-up, he identified the exact block:

  > antagonist.
  >
  > Antagonist checks the numbers behind economic arguments. Paste one person’s claim or a whole discussion: it pulls out each factual statement, keeps opinions and reasoning apart, tests every fact against published FRED data and shows the evidence behind each verdict.

- **Agent analysis or pushback:** The target block is now confirmed, replacing the initial uncertainty about which explanation he meant. Moving the explanation lower is Harel's suggestion, not a finalized layout. His quote includes the brand heading; it does not by itself select removal of the brand. Separately, the wording should match actual behavior: the visible Discussion flow currently requires structured entries, and “tests every fact” overstates the eligible economic checks. These are agent observations about the identified copy, not replacement wording approved by Harel.
- **Evidence checked and source:** Harel's pasted text matches `InputScreen`'s `input-hero` heading and `input-explainer` paragraph. `Workspace` also contains the brand in its top bar. Source inspection confirms placement in the component hierarchy; no fresh rendered-page review was performed.
- **Judgment or unresolved question:** Exact location, length and wording remain open. Preserve Harel's intent to reduce the introductory block's prominence and prioritize the main interaction.
- **Related item or correction:** [MS4-01](#ms4-01), [MS4-02](#ms4-02), [MS4-10](#ms4-10), [MS4-13](#ms4-13).

### MS4-08

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Example loading in [SingleClaimInput](../../../../apps/web/features/input/SingleClaimInput.tsx), compared with [DiscussionLiveInput](../../../../apps/web/features/input/DiscussionLiveInput.tsx).
- **Harel's original observation and reasoning:** The Claim option needs somewhere to “load an example” into the input.
- **Agent analysis or pushback:** Record an accessible example-loading action for Claim as a requested improvement. An example should populate editable input and use the real analysis path, with its relevant date context, so it demonstrates the actual experience. A specific example, selection interface or claim of reliable live results has not been chosen in this audit.
- **Evidence checked and source:** The current Claim component has input, readiness/retry, a historical-date disclosure and submission controls, but no example-loading action. Discussion has a `Load example` button that copies its example's post, comments, reference date and time zone into the form. This confirms the source-level difference; the examples were not executed in this batch.
- **Judgment or unresolved question:** Example content, number and placement remain to be selected and checked when planning/implementation is authorized.
- **Related item or correction:** [MS4-06](#ms4-06), [MS4-09](#ms4-09), [MS4-11](#ms4-11).

### MS4-09

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Clarification and recovery in [ArgumentWorkspace](../../../../apps/web/features/workspace/ArgumentWorkspace.tsx); existing [grounding proposal](../documents/GROUNDING_RECOVERY_IMPLEMENTATION_PLAN.md).
- **Harel's original observation and reasoning:** The intended mechanism is not implemented yet: when an argument is ambiguous and the engine cannot complete subclaim verification, it should ask the user for clarification in a “nice easy way.” He wants this considered as part of the frontend experience.
- **Agent analysis or pushback:** A useful interaction should explain what information is missing and make answering it easy, with clear behavior afterward. A generic failure or “Needs clarification” label alone does not deliver that interaction. Missing user context must remain distinct from unsupported calculations, provider failures and unavailable observations; not every failure is something the user can clarify. Specific questions, answer controls, preservation of completed results and the extent of rechecking remain design/engineering questions.
- **Evidence checked and source:** Current argument cards display `Needs clarification` and an execution reason. Editing submits revised argument text through `submitSingleClaim`; this is a new analysis, not a structured question-answer continuation. The existing unimplemented grounding proposal describes actionable missing-field questions plus Edit and recheck, with persistent question-answer sessions/selective reruns deferred. That proposal has not been revised or adopted as the final UX by this observation.
- **Judgment or unresolved question:** Define the simple clarification experience Harel wants before deciding how to implement it. Do not equate current status messages, experimental simulated answers or a written proposal with a working conversational recovery flow.
- **Related item or correction:** [MS4-06](#ms4-06), [MS4-11](#ms4-11); also applies to the discussion-input/context issues in [MS4-10](#ms4-10).

### MS4-10

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Discussion input in [DiscussionLiveInput](../../../../apps/web/features/input/DiscussionLiveInput.tsx) and the [request contract](../../../../packages/contracts/src/antagonist_contracts/discussion.py).
- **Harel's original observation and reasoning:** Discussion currently requires manually adding comments, and he finds that experience unattractive and cumbersome. He thinks the easiest input is for a person to copy the whole comment section and paste it into the product.
- **Agent analysis or pushback:** This narrows the earlier input vision: whole-discussion paste is now his preferred interaction to examine. It entails interpreting source boundaries, authors and reply context, rather than merely replacing several fields with one textarea. An interpretation should preserve the supplied words and make uncertainties/corrections manageable. Do not silently invent identities or truncate a longer discussion. These are consequences to address in planning, not implementation choices already approved. Screenshot/OCR remains a separate earlier aspiration.
- **Evidence checked and source:** The visible Discussion component provides a main post, separate comments with author fields, reply selectors and `Add comment`. The current contract allows one main post and up to four comments, with a total text limit. `InputScreen` also retains a legacy demo textarea, but the visible Discussion tab selects the structured live component; that demo code does not establish a live whole-discussion parser.
- **Judgment or unresolved question:** Determine the supported pasted-text formats, how the user reviews inferred structure and how longer discussions are handled. No parser, changed limit or replacement workflow has been implemented in this audit.
- **Related item or correction:** Develops [MS4-03](#ms4-03) while preserving that earlier observation; [MS4-07](#ms4-07), [MS4-09](#ms4-09).

### MS4-11

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Reference-date/time-zone disclosures in [SingleClaimInput](../../../../apps/web/features/input/SingleClaimInput.tsx) and [DiscussionLiveInput](../../../../apps/web/features/input/DiscussionLiveInput.tsx); [time-context resolution](../../../../ml/src/antagonist_ml/inference/time_resolution.py).
- **Harel's original observation and reasoning:** He does not understand what the front-page reference date/time zone do or whether they are connected to anything. He doubts users need these controls upfront and suggests obtaining needed information through the future clarification mechanism instead.
- **Agent analysis or pushback:** The fields are connected in the current source. They establish the date from which relative language such as “last month” is interpreted; the time zone determines the local submission date when no reference date is supplied. A copied historical discussion may need its original date rather than today's date. Removing the visible fields need not remove this context, but a simpler flow must establish it reliably and expose consequential assumptions for correction. The reference date does not select the historical data vintage. Harel's usability concern remains valid even though the fields have a backend purpose.
- **Evidence checked and source:** Claim passes the date from [workspace state](../../../../apps/web/state/use-workspace.ts) into the [API client](../../../../apps/web/api/client.ts), which also supplies the browser's time zone. The [API route](../../../../services/api/src/antagonist_api/main.py) passes both into the [argument pipeline](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py). Discussion sends both values in its request, and the [job repository](../../../../services/api/src/antagonist_api/jobs/repository.py) freezes the resulting time context. The controls already use collapsible disclosures; Claim exposes the date and uses browser time zone automatically, whereas Discussion exposes both. This is a source trace, not a fresh cloud behavior test or proof that every relative phrase is supported.
- **Judgment or unresolved question:** Decide when automatic context is sufficient and when to ask a focused question, and where users can see or correct the effective date. Harel prefers reduced upfront complexity; exact behavior remains open.
- **Related item or correction:** [MS4-09](#ms4-09), [MS4-10](#ms4-10), [MS4-08](#ms4-08).

### MS4-12

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Left-side navigation and history; [Workspace](../../../../apps/web/features/workspace/Workspace.tsx), [frontend state guide](../../../../apps/web/README.md), [discussion client](../../../../apps/web/api/discussion-client.ts).
- **Harel's original observation and reasoning:** A menu on the left with user history “or things like this” could be useful. He wants to think about what belongs there and how it should work.
- **Agent analysis or pushback:** Record this as a feature/layout idea to evaluate, not a finalized sidebar or a commitment to a particular storage model. Useful history would need to reopen an actual prior result and distinguish completed, incomplete and failed work. Navigation placement and saved-history behavior are separate decisions. Session-only recents and account-based history have different persistence requirements; Harel has not selected either.
- **Evidence checked and source:** The current workspace contains a top bar and workflow navigation, without a history sidebar. The frontend guide describes in-memory claim workspace state. Discussion stores one opaque job ID in `sessionStorage` and can retrieve that job through the existing job flow. That limited recovery mechanism is not a browsable history of all prior analyses; existing server job persistence alone does not establish such a product feature.
- **Judgment or unresolved question:** Sidebar contents, whether history is required, retention, retrieval and behavior across reloads/devices remain open. Do not invent a full account/workspace feature set from this suggestion.
- **Related item or correction:** [MS4-01](#ms4-01), [MS4-06](#ms4-06), [MS4-13](#ms4-13).

### MS4-13

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Visual direction for the main page; [frontend guide](../../../../apps/web/README.md).
- **Harel's original observation and reasoning:** He likes the current “clean, white, background” and says the actual design is fine as it is. A different visual direction may be considered later.
- **Agent analysis or pushback:** Clarifies the earlier broad UI/UX criticism: preserve the clean white visual foundation while examining hierarchy, input friction, navigation and completeness of interactions. A wholesale theme or branding redesign is not his current request. This does not imply that every individual component or spacing choice is already satisfactory.
- **Evidence checked and source:** Harel's explicit preference in this batch. This is a reviewer preference, not an independently measured usability or accessibility result.
- **Judgment or unresolved question:** Retain this preference as the current design constraint when forming the later plan; specific refinements can follow his remaining observations.
- **Related item or correction:** Refines [MS4-01](#ms4-01); [MS4-07](#ms4-07), [MS4-10](#ms4-10), [MS4-12](#ms4-12).

### MS4-14

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Claim's second page, in [ArgumentWorkspace](../../../../apps/web/features/workspace/ArgumentWorkspace.tsx).
- **Harel's original observation and reasoning:** After choosing Claim and Analyze claim, the second page includes an Evidence map that he considers redundant: “We can remove it.”
- **Agent analysis or pushback:** Record removal of the Evidence map from the Claim review experience as Harel's requested direction. The scope here is the Claim page he is reviewing; this does not automatically request removal of every map elsewhere. Removing this view should preserve access to the underlying claim evidence and any asserted relationships that remain relevant to the review.
- **Evidence checked and source:** At the unchanged baseline checkout `95c8ec376568dba8a514045e1c4b651d6b41eb9b`, `ArgumentWorkspace` renders Claim review and Evidence map tabs, source-evidence controls and a separate relationship section. This confirms the component structure; no browser usability check was run in this batch.
- **Judgment or unresolved question:** Carry the requested removal into the eventual Claim-page plan. The retained evidence/relationship presentation still needs to be assessed as part of the full flow.
- **Related item or correction:** [MS4-01](#ms4-01), [MS4-06](#ms4-06), [MS4-15](#ms4-15).

### MS4-15

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Claim clarification and navigation in [workspace state](../../../../apps/web/state/use-workspace.ts), [ArgumentWorkspace](../../../../apps/web/features/workspace/ArgumentWorkspace.tsx) and the [argument workflow](../../../architecture/argument-verification-flow.md).
- **Harel's original observation and reasoning:** He is using the earlier experimental example, which currently reports Needs clarification:

  > US inflation hits highest since May after prices climb 3.8% over the last year

  He wants the user to remain on the main input page when clarification is needed. A chat-like exchange should ask for the missing information there. After clarification, the system should proceed through argument breakdown, data retrieval and subclaim/relationship checks, then present Claims & evidence. The current transition to a results page containing clarification failures does not match that experience.
- **Agent analysis or pushback:** This makes the earlier clarification request more specific: unresolved ambiguity belongs in the input interaction and should block automatic advancement to the results page. The visible sequence can follow that requirement even though some internal extraction and metadata retrieval may be necessary to discover what to ask. Questions should use context already supplied and target only genuinely missing meaning. A missing date or measure is different from a calculation the engine cannot perform: “highest since” needs a range comparison, so clarification alone does not guarantee this headline can be fully checked. Unsupported operations, unavailable data and provider errors need honest outcomes rather than an endless clarification loop. Factual checks on related claims also do not establish the logical or causal relationship between them.
- **Evidence checked and source:** `submitLiveClaim` currently calls `go(1)` before awaiting the API response; accepting a response also moves to that step without a clarification-specific navigation gate. The current cards then display Needs clarification and the execution reason. Harel reports the headline's present failure; it was not rerun in this batch. The dated discussion investigation, D02 (`discussion-recovery-2026-11-29/README.md`) records both `no_schema` results and the additional range-operator need. The experimental ledger (`discussion-ledger-2026-11-29/README.md`) demonstrates execution under explicitly supplied interpretations, not verification of the article's intended meaning or an integrated feature. Current relationship handling checks factual prerequisites and keeps logical/causal validity unassessed.
- **Judgment or unresolved question:** Harel has specified where clarification should happen and when the user should advance. The later design must define readiness, answers/corrections, cancellation, mixed ready/unresolved claims and terminal capability limits. The existing grounding proposal's Edit and recheck approach must be reconciled with this requested input-page exchange when planning resumes; the proposal is unchanged during the audit.
- **Related item or correction:** Develops [MS4-09](#ms4-09) and [MS4-11](#ms4-11); [MS4-08](#ms4-08), [MS4-14](#ms4-14), [MS4-16](#ms4-16).

### MS4-16

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Claim's Compare the cases destination in [ArgumentWorkspace](../../../../apps/web/features/workspace/ArgumentWorkspace.tsx); current [discussion role generation](../../../../services/api/src/antagonist_api/discussion/generation.py) and [engine](../../../../services/api/src/antagonist_api/discussion/engine.py).
- **Harel's original observation and reasoning:** Clicking Compare the cases after a Claim leads to a message that supporting and opposing cases are only generated for Discussion. For the single-person Claim flow, he instead wants the arbiter agent to give approximately two sentences assessing the argument on that page.
- **Agent analysis or pushback:** Record a useful, concise Claim-specific assessment at the destination that currently has no generated content. The assessment should summarize what the actual evidence establishes and leaves unresolved; two fluent sentences must not invent a verdict or turn unsupported/unavailable checks into factual refutations. Discussion's two-case flow remains a separate product path. Whether the new assessment reuses a model, prompt helper or a distinct role is an engineering choice: the current discussion arbiter cannot simply be called unchanged without its two case inputs.
- **Evidence checked and source:** The Claim component offers a Compare the cases button that navigates to step 2, where it renders the exact discussion-only notice Harel describes. The live discussion engine requires completed support and oppose roles before running its arbiter; `messages_for` supplies the arbiter with original evidence plus both case outputs. No working two-sentence Claim arbiter was found in this inspected path, and no new model call was run.
- **Judgment or unresolved question:** Preserve the requested short assessment and Claim-specific purpose. Its label, evidence input, relationship scope and behavior for partial/unavailable results need definition; this observation does not approve extending the discussion verdict to single claims without validation.
- **Related item or correction:** Refines the Claim/Discussion distinction left open in [MS4-02](#ms4-02) and [MS4-05](#ms4-05); [MS4-15](#ms4-15), [MS4-17](#ms4-17).

### MS4-17

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Agent behavior and engineering review: [discussion engine](../../../../services/api/src/antagonist_api/discussion/engine.py), [role prompts and validation](../../../../services/api/src/antagonist_api/discussion/generation.py), [job stages](../../../../services/api/src/antagonist_api/jobs/repository.py) and [argument execution](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py).
- **Harel's original observation and reasoning:** He used AI to create the agents and is concerned that he needs to understand what they actually do, including how the plan and verdict are produced. He wants a deeper examination of the agents in addition to the frontend audit.
- **Agent analysis or pushback:** Record this as a substantive review requirement. It should trace the executable sequence, each role's prompt and supplied evidence, model/configuration, generated output, citations, validation, failure behavior and the boundary between interpretation and factual calculation. The name “agent” alone does not establish an autonomous planner. A useful review should show actual inputs, outputs and checks for representative runs, including this unresolved headline, rather than treating readable prompts or well-formed output as proof of sound conclusions.
- **Evidence checked and source:** The inspected implementation defines fixed source-check/assembly/support/oppose/arbiter stages. Both case roles receive the same assembled evidence; the arbiter also receives both cases. Role outputs pass schema, citation and selected semantic safeguards, while numerical verification runs separately through the argument pipeline's verifier. The [discussion guide](../../../architecture/discussion-verification-flow.md) explicitly distinguishes these safeguards from independent semantic acceptance. The old [services/agents directory](../../../../services/agents/README.md) is retired scaffolding; it is not the active MS4 agent implementation. This was an initial source trace, not the completed deeper agent-quality review or a fresh cloud configuration check.
- **Judgment or unresolved question:** Deeper agent review remains open for the subsequent investigation/plan. Harel has not declared the frontend audit finished or selected fixes to these roles. Preserve the distinction between deterministic factual verdicts, generated assessments and the product's final presentation.
- **Related item or correction:** [MS4-05](#ms4-05), [MS4-06](#ms4-06), [MS4-15](#ms4-15), [MS4-16](#ms4-16).

### MS4-18

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Claim example and independent subclaim review; [frontend guide and documented example](../../../../apps/web/README.md).
- **Harel's original observation and reasoning:** He tried a different example, which he describes as the supplied/load example:

  > Personal consumption expenditures fell by more than 10 percent from March 2020 to April 2020; therefore, industrial production fell from March 2020 to April 2020.

  In Claims & evidence, independently checking whether each subclaim is supported looks useful to him: “it's actually Good, I guess.” His concern begins with the relationship assessment, rather than with this example's individual factual checks.
- **Agent analysis or pushback:** Preserve independent, inspectable subclaim results as a part of the experience Harel tentatively likes. Two supported claims do not by themselves support the inference connecting them. Record this as his observation of this example, not a general acceptance result for extraction or factual checking. His reference to loading the example does not resolve the earlier request for an explicit Claim example-loading action.
- **Evidence checked and source:** Harel supplied the exact text and later pasted a factual-gate message saying the factual claims are supported. The frontend README identifies this text as the initial example restored on reload and records a November 27 local run that resolved it to `PCE` and `INDPRO`, supported both facts and completed on-demand ERE. That is dated local evidence, not a fresh verification of his present deployment or a receipt of the current resolved series IDs. The checkout remains at `95c8ec376568dba8a514045e1c4b651d6b41eb9b`; no live analysis was rerun in this batch.
- **Judgment or unresolved question:** Keep the successful per-claim review behavior in the later plan, while investigating this example's relationship/statistical path separately.
- **Related item or correction:** [MS4-08](#ms4-08), [MS4-14](#ms4-14), [MS4-19](#ms4-19), [MS4-20](#ms4-20).

### MS4-19

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Relationship recognition, ERE routing and statistical presentation; [factual gate](../../../../services/api/src/antagonist_api/orchestration/argument_gate.py), [ERE adapter](../../../../services/api/src/antagonist_api/orchestration/ere_adapter.py), [metric mapping](../../../../packages/contracts/src/antagonist_contracts/ere_mapping.py), [ERE panel](../../../../apps/web/features/workspace/ERERelationshipEvidence.tsx).
- **Harel's original observation and reasoning:** The system recognizes “therefore,” but does not provide the ERE correlation metrics/assessment he expects for the two measures. He suspects a problem in how the subclaims' series are used by ERE and wants it investigated. When asked for the exact output, he supplied:

  > Relationship assessment
  > C1 → C2therefore
  > Factual checks
  > Factual claims supported; the asserted relationship is not established by those facts. Statistical context, when eligible and available, is reported separately.
  > Inference
  > Relationship: Not assessed.
  > Statistical context
  > Not testedNot supported. This profile needs an explicit adjacent-month CPIAUCSL percentage change as the premise and a UNRATE level comparison as the conclusion; year-over-year inflation and other transformations are different metrics.
  > Each claim keeps its own factual result. No statistical or causal conclusion is available for this re

  The pasted final sentence ends at “re”; its missing ending has not been reconstructed as user evidence.
- **Agent analysis or pushback:** The specific message identifies a profile restriction, rather than proving bad PCE/INDPRO data or a failed regression. It exactly matches the frozen v1 mapper's `metric_mismatch` message. In the inspected adapter, that mapping refusal returns an unsupported status before calling the ERE service, so this response contains no ERE fit for the intended pair. The broader on-demand mapping can pass two distinct resolved series to a historical fit, but the pasted response is subject to the fixed CPI-growth/unemployment profile. The precise deployment/configuration reason still needs verification.

  Recognition of “therefore” records the author's asserted inference; it does not establish that one measure influenced the other. “Relationship: Not assessed” is deliberately separate from the optional statistical result and remains so even when ERE completes. The implemented ERE diagnostic uses regression lags, controls and in-sample predictor selection; it is not a simple correlation coefficient or a test proving the March–April 2020 mechanism. The presentation must make the difference between supported facts, an unsupported statistical profile and unassessed reasoning understandable. Harel's requested metrics/assessment remain a product requirement to clarify, not authorization to relabel predictor retention as causation or invent a metric.
- **Evidence checked and source:** Harel's pasted UI output, matched against executable mapping/adapter code at the baseline. [ArgumentPipeline](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py) reads `ERE_ON_DEMAND`, defaulting to false; that is a code default, not a live environment check. [On-demand ERE](../../../../services/ere/README.md#on-demand-v2) and the [routing handoff](../../../team/ERE_ROUTING_HANDOFF.md) describe the alternative path. Current [series preparation](../../../../ml/src/antagonist_ml/ere/live.py) excludes controls whose series duplicate the chosen target/predictor, so a duplicate-control defect is not established by this message. The earlier documented local success with this example does not establish cloud availability or today's behavior.
- **Judgment or unresolved question:** Investigate the actual selected series, passed gate, chosen ERE mode, API/service versions and endpoint availability for the user's run, then the returned diagnostic and UI rendering. Determine the useful statistical information the product can honestly provide and how it differs from the argument's factual and inference statuses. The exact refusal is now captured; the underlying deployment/configuration cause and any fix remain open. No settings, service, model or application code were changed.
- **Related item or correction:** [MS4-15](#ms4-15), [MS4-17](#ms4-17), [MS4-18](#ms4-18); complements the earlier ERE review references without revising them.

### MS4-20

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Claim Perspectives destination in [ArgumentWorkspace](../../../../apps/web/features/workspace/ArgumentWorkspace.tsx).
- **Harel's original observation and reasoning:** For the PCE/industrial-production example, Perspectives still does not provide an assessment. He recognizes that the single-claim agent has not been built and is recording the issue now so a decision can be made later.
- **Agent analysis or pushback:** This is additional evidence for the existing Claim-assessment gap in MS4-16, including a case where the individual factual checks are supported. Fixing ERE routing alone would not add the missing generated Claim assessment. Preserve this connection without inferring a new implementation request or changing the earlier proposal of approximately two sentences.
- **Evidence checked and source:** Harel's report for this second example. The current Claim component's step-2 branch renders the discussion-only notice; it does not generate a Claim assessment. This agrees with the earlier source trace, without a fresh browser or model run.
- **Judgment or unresolved question:** Carry this example into the later decision about Claim Perspectives and the agent review. Harel explicitly defers deciding what to do with it until after recording the problem.
- **Related item or correction:** Follow-up to [MS4-16](#ms4-16); [MS4-17](#ms4-17), [MS4-18](#ms4-18), [MS4-19](#ms4-19).

### MS4-21

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Claim/Discussion API separation and shared verification: [Claim route](../../../../services/api/src/antagonist_api/main.py), [Discussion routes](../../../../services/api/src/antagonist_api/routes/discussions.py), [Discussion engine](../../../../services/api/src/antagonist_api/discussion/engine.py).
- **Harel's original observation and reasoning:** He wants to confirm that Claim and Discussion have different endpoints and do not override each other. He understands Claim as the original building block, with Discussion built on top and each comment passing through the same underlying verification pipeline.
- **Agent analysis or pushback:** The inspected code has separate public routes: `POST /api/v1/analyze` returns Claim analysis; `POST /api/v1/discussions` creates a discussion job, with `GET /api/v1/discussions/{job_id}` for results and a separate cancellation route. Discussion calls the shared `ArgumentPipeline` internally for eligible source text; it does not submit a comment through the browser's Claim workflow. Shared implementation is intentional, so a change to the common verifier can affect both flows even though their requests and result records differ. Separate endpoints alone are not proof of complete runtime isolation.
- **Evidence checked and source:** Source inspection at unchanged baseline `95c8ec376568dba8a514045e1c4b651d6b41eb9b`. The [job repository](../../../../services/api/src/antagonist_api/jobs/repository.py) uses owner-scoped job IDs, input revisions and idempotency conflict checks. The frontend has separate [Claim state](../../../../apps/web/state/workflow.ts) and [Discussion job state](../../../../apps/web/state/use-discussion-workspace.ts); Claim result actions are ignored outside Claim mode, and Discussion rejects stale asynchronous completions. However, changing modes deliberately clears the in-memory Claim result, so preserving work across mode changes is a separate UX/history issue. This was a code trace, not a concurrent-request, browser or cloud isolation test.
- **Judgment or unresolved question:** API separation and shared-pipeline reuse are confirmed in current code. The later verification should exercise mode switching, cancellation and late responses, and decide which prior results the product should retain. Do not infer that switching modes currently saves a Claim history.
- **Related item or correction:** [MS4-12](#ms4-12), [MS4-17](#ms4-17), [MS4-22](#ms4-22), [MS4-24](#ms4-24).

### MS4-22

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Claim interpretation, retrieval, factual verification and argument gating: [pipeline](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py), [retrieval](../../../../services/api/src/antagonist_api/retrieval.py), [factual gate](../../../../services/api/src/antagonist_api/orchestration/argument_gate.py).
- **Harel's original observation and reasoning:** His understanding is that Jev decomposes an argument into subclaims and relationships, RAG/reranking finds matching time series, and numerical checks verify each subclaim. He wants a gate so that, if one subclaim is incorrect, “the whole argument is incorrect,” giving a clear argument-level outcome before ERE and agent interpretation.
- **Agent analysis or pushback:** The overall sequence is close, but Jev's relationship extraction records what the author asserts; it does not validate that inference. For an eligible statement, the current path resolves its context, retrieves metadata candidates, grounds a typed series/calculation specification, then obtains observations and runs deterministic verification. Reranking can help candidate ordering when active; neither its score nor its top candidate establishes truth. The existing gate is per supported relationship, using its required premise(s) and conclusion, rather than a universal verdict over every sentence in the submission. With a supported positive `all_of` structure and sufficiently resolved extraction, a refuted required fact makes that argument **not supported as stated**. A false premise does not imply that the conclusion is false, and an unrelated false statement must not invalidate every other argument. Unresolved or unsupported checks are not factual refutations.
- **Evidence checked and source:** Current `assess_relationships` distinguishes `passed`, `failed`, `unresolved` and `unsupported`; failed required IDs are named and independent factual results are preserved. ERE enrichment only proceeds after a passed gate. The pipeline's retrieval/grounding/observation calls establish the sequence. [Reranker configuration](../../../../services/rag_api/reranker.py) supports off/shadow/active modes and availability failures; its live deployment state was not rechecked, so Harel's conceptual sequence does not establish that reranking ran on his requests.
- **Judgment or unresolved question:** The required-fact gate already exists within explicit structural limits. Later UI wording and any concise argument assessment should explain which premise failed and preserve the conclusion's independent status. Clarify any desired broader argument policy without replacing these distinctions with a blanket false verdict.
- **Related item or correction:** [MS4-15](#ms4-15), [MS4-16](#ms4-16), [MS4-18](#ms4-18), [MS4-21](#ms4-21).

### MS4-23

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Meaning of ERE output and the requested relationship metrics: [regression selection](../../../../ml/src/antagonist_ml/ere/selection.py), [transform preparation](../../../../ml/src/antagonist_ml/ere/features.py), [statistical-context UI](../../../../apps/web/features/workspace/ERERelationshipEvidence.tsx).
- **Harel's original observation and reasoning:** After factual checks he expects ERE to examine the relationship between the subclaims' series. He asks what correlation threshold is used and wants the product to distinguish no correlation, positive correlation and negative correlation. He explicitly accepts that this cannot establish causality, and wants the statistical information available to the later agents.
- **Agent analysis or pushback:** The requested signed relationship summary is not what the current ERE selection diagnostic computes. Current code uses a lagged regression with target history and control series, selects lags using BIC, and removes predictor blocks when doing so strictly lowers BIC. It reports whether the claim predictor survives this in-sample selection; there is no correlation-coefficient cutoff. The `0.05` default belongs to ADF stationarity testing, not a correlation threshold. Its report explicitly marks direction as not assessed. Retention does not supply a single positive/negative effect, and removal does not establish zero correlation or no relationship. Lag coefficients, transformations and the analysis window complicate any signed summary. Preserve Harel's desired information as a modeling/product requirement; do not invent a threshold or promise the current diagnostic already answers it.
- **Evidence checked and source:** `select_predictors`, `choose_lag_order` and `backward_bic` establish the selection rule and in-sample/direction/causality statuses. The [Discussion evidence payload](../../../../services/api/src/antagonist_api/discussion/generation.py) already includes attached statistical context when available, so the agents can receive the current diagnostic. This does not establish a validated signed-effect summary, correlation test or independent forecasting result. No new statistical experiment was run.
- **Judgment or unresolved question:** Later decide which relationship question, measure, window, controls, uncertainty and interpretation the product should support, including an honest “insufficient evidence” outcome. Preserve the distinction between a diagnostic finding no added value and evidence that an association is absent. This extends the open ERE review rather than authorizing a model change now.
- **Related item or correction:** Develops [MS4-19](#ms4-19); [MS4-05](#ms4-05), [MS4-17](#ms4-17), [MS4-22](#ms4-22), [MS4-24](#ms4-24).

### MS4-24

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Discussion classification, per-source verification, case building and arbitration: [engine](../../../../services/api/src/antagonist_api/discussion/engine.py), [role generation](../../../../services/api/src/antagonist_api/discussion/generation.py), [implemented flow](../../../architecture/discussion-verification-flow.md).
- **Harel's original observation and reasoning:** He sees Discussion as classifying comments by support/opposition, sending each through the Claim pipeline, then having two agents build their respective cases, like advocates in court. An arbitrator/judge analyzes what both cases represent and say. He wants this understanding settled before reviewing the actual Discussion workflow, and does not want to build the missing Claim agent first.
- **Agent analysis or pushback:** This broadly matches the layered architecture, with two qualifications. First, sources without an eligible self-asserted claim do not need numerical execution; opinions and questions still remain in the evidence record. Second, both case builders receive the same complete assembled evidence, not disjoint sets of comments selected solely by initial stance labels. Each is instructed to acknowledge contrary or unresolved evidence and can lack a defensible case. The arbiter receives both completed cases plus the original evidence; generated advocacy is not new factual evidence. The court analogy describes product roles, not independent correctness certification or a requirement to declare a winner.
- **Evidence checked and source:** `DiscussionEngine` classifies each source, calls `ArgumentPipeline` where attribution permits, and binds results to exact source spans. The job sequence is classify/verify per source, assemble, support, oppose, arbiter. `messages_for` supplies a shared evidence view to both case roles and adds both outputs for the arbiter. These are inspected code paths, not a fresh model-quality test or evidence that every wording is handled correctly.
- **Judgment or unresolved question:** Preserve the common evidence and source-ownership boundaries in any changes. Continue the Discussion audit next, as Harel requests; the Claim assessment remains a later decision. Review whether actual generated cases satisfy these intended roles during the deeper agent investigation.
- **Related item or correction:** [MS4-05](#ms4-05), [MS4-16](#ms4-16), [MS4-17](#ms4-17), [MS4-21](#ms4-21), [MS4-25](#ms4-25), [MS4-26](#ms4-26).

### MS4-25

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Discussion target assumptions: [request/result contracts](../../../../packages/contracts/src/antagonist_contracts/discussion.py), [classification instructions](../../../../ml/src/antagonist_ml/inference/discussion_classification.py), [target assembly](../../../../services/api/src/antagonist_api/discussion/engine.py).
- **Harel's original observation and reasoning:** The current approach assumes a main argument or statement that everyone is commenting on, but a real comment section does not necessarily have one shared proposition. He is unsure how this should be handled and wants it included in the discussion.
- **Agent analysis or pushback:** This is a real scope limitation in the current representation. A root post and a single agreed proposition are different things: replies may challenge another reply, address different parts of a post or introduce another topic. Classifying every source against one invented or oversimplified target can distort its position. A future approach may need an explicitly chosen focus or multiple identifiable propositions, but Harel has not selected a design. Preserve uncertainty and reply context rather than forcing every comment into one of two sides.
- **Evidence checked and source:** `DiscussionRequest` requires one main post. The assembled target copies that complete post, and classification explicitly asks for stance toward the main post separately from the reply target. The contract can label the target descriptive, normative, mixed or unclear; those labels do not provide general multi-target discussion handling.
- **Judgment or unresolved question:** Determine the desired experience when there is no clear main claim, the root is a question, or the conversation contains several disagreements. How to identify/confirm a focus and how to compare positions without forcing a binary debate remain open.
- **Related item or correction:** [MS4-02](#ms4-02), [MS4-03](#ms4-03), [MS4-10](#ms4-10), [MS4-24](#ms4-24), [MS4-26](#ms4-26).

### MS4-26

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Discussion composition, stance, opinions and inflammatory language: [classification contract](../../../../packages/contracts/src/antagonist_contracts/discussion.py), [classification model](../../../../ml/src/antagonist_ml/inference/discussion_classification.py), [results UI](../../../../apps/web/features/discussion/DiscussionResultView.tsx).
- **Harel's original observation and reasoning:** The product must organize what both sides claim and what is factually supported, while also showing how many comments are inflammatory and from which side, and how many are opinions. Support/opposition alone is insufficient. This is central to his aim of filtering noise and confronting confirmation bias in a real social-media comment section.
- **Agent analysis or pushback:** Record requested discussion-level counts, including inflammatory comments by side and opinion counts, alongside the evidence comparison. Stance, content type, tone and factual support are separate dimensions: one comment can support a position, contain an opinion and a checkable fact, and use inflammatory language simultaneously. These categories must not be displayed as a mutually exclusive partition. Mixed/neutral/unclear positions and uncertain classifications need to remain visible rather than being assigned to a side. Counts should refer to the supplied/analyzed sample with an explicit denominator, distinguish comments from the root post or individual claims, and allow inspection of the contributing sources. They do not establish which side is correct or measure population-wide opinion or actual bias reduction. Reducing presentation noise should preserve substantive claims and original-source access.
- **Evidence checked and source:** The existing schema supports `supports`, `refutes`, `mixed`, `neutral`, `unclear`; multiple content types including opinion, factual assertion, argument, question and reaction; relevance; and an inflammatory flag that can be unknown. `refutes` here names expressed opposition, not a successful factual refutation. Current UI shows per-source classifications and inflammatory badges plus an all-contribution table. The inspected Discussion components do not implement the requested aggregate opinion/inflammatory counts by stance. Model labels are not independently verified truth about speakers or tone.
- **Judgment or unresolved question:** Define the summary/grouping and inspectable counts during the later plan, accounting for uncertain labels, overlapping categories, sampling limits and the target issue in MS4-25. Harel will next audit the actual Discussion screens; no chart, filter, deletion rule or classification-model change is selected now.
- **Related item or correction:** Develops [MS4-02](#ms4-02) and [MS4-05](#ms4-05); [MS4-10](#ms4-10), [MS4-24](#ms4-24), [MS4-25](#ms4-25).

### MS4-27

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Discussion input; [DiscussionLiveInput](../../../../apps/web/features/input/DiscussionLiveInput.tsx).
- **Harel's original observation and reasoning:** Beginning his actual Discussion walkthrough, he reiterates that manually adding comments is annoying and a poor input experience.
- **Agent analysis or pushback:** This reinforces the whole-discussion paste preference already recorded in MS4-10. Preserve it as observed friction in the workflow; it does not select a new parsing implementation or expand screenshot scope.
- **Evidence checked and source:** Harel's current walkthrough report and the previously inspected structured input at unchanged checkout `95c8ec376568dba8a514045e1c4b651d6b41eb9b`. No new browser interaction was performed in this batch.
- **Judgment or unresolved question:** Keep this friction connected to the input redesign discussion and source-reconstruction questions already open.
- **Related item or correction:** Reinforces [MS4-10](#ms4-10); [MS4-25](#ms4-25).

### MS4-28

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Discussion latency and possible parallel verification; [job scheduling](../../../../services/api/src/antagonist_api/jobs/repository.py), [worker execution](../../../../services/api/src/antagonist_api/jobs/runtime.py), [discussion stages](../../../../services/api/src/antagonist_api/discussion/engine.py).
- **Harel's original observation and reasoning:** Processing is “very slow.” He suggests parallel work: after Jev's classification, decompose and verify the different comments through the shared pipeline concurrently.
- **Agent analysis or pushback:** Record bounded parallel source verification as a performance direction to investigate, not an implemented optimization or guaranteed speedup. Each verification needs its own classification/attribution context; downstream case building needs an assembled evidence revision, and the arbiter needs both cases. Independent source checks offer potential concurrency, but the current durable job protocol permits one active stage per job. Parallelism therefore involves scheduling, checkpoints, shared usage limits, cancellation and partial-result integrity, rather than simply launching more tasks against the existing lease. Measure where time is spent before choosing concurrency or claiming a latency gain.
- **Evidence checked and source:** The repository orders classify/verify stages per source, then assemble/support/oppose/arbiter. `claim()` refuses work while the job holds a lease and chooses the first pending stage; the worker executes and completes that stage. Worker logs already include stage duration. The [Jev client](../../../../services/api/src/antagonist_api/extraction/jev_client.py) has a process-local three-session semaphore, which is not evidence of provider-wide capacity or current cloud quotas. No new timing, load or concurrency experiment was run.
- **Judgment or unresolved question:** Establish the actual latency breakdown and feasible bounded concurrency while preserving source ownership and consistent evidence. Harel has raised the optimization opportunity; no scheduler change, concurrency setting or performance target is selected now.
- **Related item or correction:** [MS4-06](#ms4-06), [MS4-21](#ms4-21), [MS4-24](#ms4-24), [MS4-29](#ms4-29).

### MS4-29

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Processing UI in [DiscussionLiveWorkspace](../../../../apps/web/features/discussion/DiscussionLiveWorkspace.tsx) and [status wording](../../../../apps/web/features/discussion/status-copy.ts).
- **Harel's original observation and reasoning:** The processing presentation is unattractive and confusing. He cannot understand what happens before or after other steps, and wants it improved, although he has not chosen how.
- **Agent analysis or pushback:** Capture a need for comprehensible progress: what is happening, what is already available and what remains. His phrase about the processing UI is recorded as presentation feedback, not evidence of a security/data leak. Useful user-facing stages need not expose raw worker identifiers. A progress display must distinguish completed work from partial, skipped or failed work and must not imply an accurate time estimate when it only counts stages. Clearer progress and reduced runtime are separate needs.
- **Evidence checked and source:** The current page displays a status heading and a bar based on completed stages divided by total stages. A Processing details disclosure shows internal stage IDs, statuses, error codes and report acceptance separately. These stages can have different durations; the bar is not an elapsed/remaining-time estimate. Source inspection identifies what is rendered, but Harel's visual/usability judgment has not been independently reproduced in a browser.
- **Judgment or unresolved question:** Decide the plain-language stage grouping, ordering and incomplete-result behavior with the later UX work. Do not assume a new spinner or animation alone addresses the confusion.
- **Related item or correction:** [MS4-06](#ms4-06), [MS4-28](#ms4-28), [MS4-30](#ms4-30).

### MS4-30

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Discussion Claims & evidence information hierarchy; [result rendering](../../../../apps/web/features/discussion/DiscussionResultView.tsx).
- **Harel's original observation and reasoning:** Claims & evidence feels overwhelming and contains redundant information. Even though he built the system, he does not understand everything shown. “We need to decide what we are keeping on this page.” He wants further discussion before deciding how to simplify it.
- **Agent analysis or pushback:** Record an information-hierarchy problem, not a selected deletion list. My working interpretation is that users need to understand the main findings before inspecting classification, calculation and provenance details. Some existing disclosures already hide details, so merely adding more collapsible sections is not an established solution. Simplification should preserve access to evidence and meaningful uncertainty without asking users to understand internal processing terminology first.
- **Evidence checked and source:** The inspected evidence view contains every-contribution cards with factual checks and source controls, per-source classifications/relationships, an all-contribution classification table, and limitations/provenance disclosures; the surrounding workspace also presents processing state. Harel has not provided a final keep/remove list or a screenshot in this batch. This inventories code-level content, not a new usability test or proof that every section is redundant.
- **Judgment or unresolved question:** Define the page's primary user question, essential visible content and supporting detail. Keep Harel's request for more discussion open; do not resolve the hierarchy solely from this inventory.
- **Related item or correction:** [MS4-26](#ms4-26), [MS4-29](#ms4-29), [MS4-33](#ms4-33), [MS4-34](#ms4-34).

### MS4-31

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Perspectives ordering in [DiscussionResultView](../../../../apps/web/features/discussion/DiscussionResultView.tsx).
- **Harel's original observation and reasoning:** He wants the arbiter assessment at the top, with the opposing and supporting cases beneath it.
- **Agent analysis or pushback:** Record this as a concrete presentation preference: lead with the overall assessment, then let the user examine the two cases. Display order is separate from execution order; the arbiter still depends on the evidence and both case outputs. No mobile arrangement, exact layout or new generation dependency is selected by this preference.
- **Evidence checked and source:** Current Perspectives markup shows the original target, then the supporting/opposing cases, followed by the arbiter. The requested leading assessment differs from this ordering. No markup was changed or rendered anew.
- **Judgment or unresolved question:** Carry arbiter-first presentation into the later plan, including an honest unavailable/pending state when that assessment has not completed.
- **Related item or correction:** [MS4-05](#ms4-05), [MS4-24](#ms4-24), [MS4-32](#ms4-32).

### MS4-32

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** User-facing agent explanations; [role rendering](../../../../apps/web/features/discussion/DiscussionResultView.tsx) and [generation prompts](../../../../services/api/src/antagonist_api/discussion/generation.py).
- **Harel's original observation and reasoning:** Perspectives has too much text and is hard to understand. He wants a few readable, informative sentences from each agent. In his experience, the current text mostly mentions the time series and does not explain enough of what matters. He recognizes that the content comes from the agents and wants to determine what each should actually say.
- **Agent analysis or pushback:** This concerns both the generated explanation and its presentation. A short explanation should communicate the case or assessment and the significance of its evidence, rather than rely on series identifiers to carry the meaning. Brevity should preserve important disagreement, unsupported premises and uncertainty. Changing font size or mechanically truncating existing text would not establish a faithful concise explanation. The precise content contract and length have not been chosen; retain “a few sentences” as Harel's direction rather than inventing an exact word limit.
- **Evidence checked and source:** Each completed role currently renders its summary and a separate Conclusion and limits section, plus expandable per-contribution assessments and role provenance. The prompt permits one to three focused summary paragraphs and one to three conclusion paragraphs per role, which can yield substantial visible prose across three roles. No actual generated response from this walkthrough was supplied or rerun, so claims about its specific wording remain Harel's reported experience.
- **Judgment or unresolved question:** Define the distinct job of each short explanation and the evidence that must support it; decide which longer material belongs behind inspection controls. Evaluate representative outputs during the deeper agent review rather than assuming shorter text is automatically more useful or accurate.
- **Related item or correction:** [MS4-05](#ms4-05), [MS4-17](#ms4-17), [MS4-24](#ms4-24), [MS4-31](#ms4-31), [MS4-33](#ms4-33), [MS4-34](#ms4-34).

### MS4-33

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Source/citation clarity in [DiscussionResultView](../../../../apps/web/features/discussion/DiscussionResultView.tsx).
- **Harel's original observation and reasoning:** Including all the sources seems useful, but as a user he is not sure what he is looking at or how to interpret them.
- **Agent analysis or pushback:** Preserve inspectability while making source references understandable. A citation to someone's original comment shows what they said; a data/check citation may show the evidence for a numerical result. Those are different evidential functions. My interpretation is that labels and the inspection path need to explain that distinction without forcing users to decode internal IDs. Harel has not requested deleting citations or hiding all original comments.
- **Evidence checked and source:** Narrative citation buttons currently display registry IDs with colons replaced by separators. Their inspection drawer branches among source text, factual checks and relationship evidence. The functions exist, but their existence does not establish that their labels or meaning are clear to users.
- **Judgment or unresolved question:** Decide how to identify the speaker/original text versus the official data and calculation, and how much detail the default view needs. Preserve traceability when shortening agent prose.
- **Related item or correction:** [MS4-05](#ms4-05), [MS4-26](#ms4-26), [MS4-30](#ms4-30), [MS4-32](#ms4-32), [MS4-34](#ms4-34).

### MS4-34

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Division of responsibilities between Claims & evidence and Perspectives; [shared result component](../../../../apps/web/features/discussion/DiscussionResultView.tsx).
- **Harel's original observation and reasoning:** He feels there is duplication between Claims & evidence and Perspectives, adding to the volume of information and confusion.
- **Agent analysis or pushback:** Record the need to decide what each page contributes and which repeated material helps orientation versus creates unnecessary reading. A possible distinction to discuss is factual inspection on Claims & evidence and concise comparison/assessment on Perspectives, with references linking back to the underlying checks. This is an agent interpretation, not a finalized screen design. Shared source evidence does not have to be narrated in full on both pages, but relevant context and uncertainty should remain accessible.
- **Evidence checked and source:** Evidence mode renders the contributions and their checks. Perspectives repeats the original target and gives each role a summary, conclusion and expandable assessment of every contribution; both views expose job/evidence provenance. These are identifiable overlaps in the component, not proof that every repetition should be removed or that two pages should be merged.
- **Judgment or unresolved question:** Discuss the unique purpose and visible content of each page before selecting removals, relocation, combined views or revised agent outputs. Preserve the current audit as collection rather than treating this as approval for a redesign.
- **Related item or correction:** [MS4-30](#ms4-30), [MS4-31](#ms4-31), [MS4-32](#ms4-32), [MS4-33](#ms4-33).

### MS4-35

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Active discussion agents; [generation implementation](../../../../services/api/src/antagonist_api/discussion/generation.py).
- **Harel's original observation and reasoning:** “we should investigate the agents, exactly what's going into them and how the prompt engineering is working there and the output.” He is concerned about these details but is unsure which resulting changes should happen now versus in a later plan.
- **Agent analysis or pushback:** This renews MS4-17 as an explicit investigation request. Trace actual inputs, active prompts, dependencies, validation and displayed outputs; do not substitute retired agent scaffolds or successful schema parsing for semantic quality. Investigation does not authorize rewriting the agents.
- **Evidence checked and source:** [Findings F07](CODE_REVIEW_FINDINGS_2026-11-30.md#f07--agent-inspection-input-instructions-output-and-limits) records the current evidence packet, role instructions, provider configuration, output shape, six historical real-provider cases and a fresh controlled validation counterexample. Historical model runs are labeled separately from fresh offline probes.
- **Judgment or unresolved question:** The requested investigation is recorded. Concise output content and semantic acceptance criteria remain decisions for the next discussion, including what must be addressed for MS4.
- **Related item or correction:** [MS4-17](#ms4-17), [MS4-24](#ms4-24), [MS4-32](#ms4-32).

### MS4-36

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Reranker integration; [runtime policy](../../../../services/rag_api/reranker.py), [grounding questions](../../../../ml/src/antagonist_ml/inference/jev_questions.py).
- **Harel's original observation and reasoning:** He knows generally how a reranker works but wants to see “how does it's actually affecting the pipeline?”
- **Agent analysis or pushback:** Inspect where candidates are ranked, which candidates can move, mode/fallback behavior, what grounding receives and whether the current checkpoint can load. A ranking score is not a truth probability; enabling a setting is not evidence of better final verification.
- **Evidence checked and source:** [Findings F09](CODE_REVIEW_FINDINGS_2026-11-30.md#f09--reranker-effect-and-the-actual-checkpoint-failure) traces the production path and records a fresh failure loading the actual local checkpoint because its document version is v2 while the runtime requires v3. Actual cloud configuration remains pending authenticated inspection.
- **Judgment or unresolved question:** Runtime influence and the local artifact blocker are established. A current active-versus-base quality comparison and effective cloud mode are not established by this review.
- **Related item or correction:** [MS4-21](#ms4-21), [MS4-35](#ms4-35), [MS4-37](#ms4-37).

### MS4-37

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** Future reranker uses; no detailed proposal supplied yet.
- **Harel's original observation and reasoning:** “I have some ideas, for later, how we can use the re-ranker, for additional purposes. but, for now, just, you know, write down that I have some ideas about this.”
- **Agent analysis or pushback:** Preserve that Harel has additional ideas without inventing their content, selecting an architecture or making them MS4 commitments.
- **Evidence checked and source:** Harel's message; [findings F09](CODE_REVIEW_FINDINGS_2026-11-30.md#f09--reranker-effect-and-the-actual-checkpoint-failure) explicitly keeps this separate from current runtime findings.
- **Judgment or unresolved question:** Await Harel's explanation when he chooses to discuss it. No implementation or prioritization decision has been made.
- **Related item or correction:** [MS4-36](#ms4-36).

### MS4-38

- **Date:** November 30, 2026.
- **Plan section, system area or source link:** QA, bug investigation and transition from observation collection to evidence review; [test guide](../../../../tests/README.md).
- **Harel's original observation and reasoning:** “we didn't do actually a good, QA, and bug fix for a long time, and, we should do this also.” He then says this is “pretty much everything” he wanted to explain and asks the agent to understand all audit observations, inspect how the code operates, perform requested checks/tests and write findings. “And then we will write a plan and I will, review it and we will decide together, what to do.”
- **Agent analysis or pushback:** This is explicit completion of his observation collection and authorization to investigate and write evidence beyond this audit file. It is not authorization to implement fixes, integrate experiments, deploy or revise the existing plan. His concern is not proof that automated QA is absent; inspect actual test and CI results and distinguish them from real-provider/product acceptance.
- **Evidence checked and source:** [Findings F10](CODE_REVIEW_FINDINGS_2026-11-30.md#f10--fresh-qa-results-and-their-limits) records fresh API/frontend/browser/RAG/ERE checks, current-SHA GitHub status and explicit failures/limitations. [F11](CODE_REVIEW_FINDINGS_2026-11-30.md#f11--deployment-verification-remains-an-explicit-open-item) preserves the pending cloud-authentication check. Raw evidence and reproduction notes are saved separately (`2026-11-30-code-review/README.md`).
- **Judgment or unresolved question:** Observation collection is Finished. Findings and unresolved choices are ready for Harel's review before a new implementation plan. No teammate agreement, product acceptance or successful fix is inferred from completion.
- **Related item or correction:** All earlier observations; [MS4-06](#ms4-06), [MS4-35](#ms4-35), [MS4-36](#ms4-36).

## Open items

**Closing update:** the original open-item wording below is preserved as the collection record. The [code/test findings](CODE_REVIEW_FINDINGS_2026-11-30.md) now answer the requested investigations where evidence permits. These entries are not a claim that all checks remain undone. Current unresolved product choices are collected in [F12](CODE_REVIEW_FINDINGS_2026-11-30.md#f12--what-must-be-discussed-before-writing-the-implementation-plan); current deployment uncertainty is in F11.

- [MS4-01](#ms4-01), [MS4-06](#ms4-06), [MS4-13](#ms4-13): Frontend quality and intended behavior are Harel's first focus; preserve the clean white design. Continue collecting his concerns before selecting implementation work or claiming readiness.
- [MS4-02](#ms4-02), [MS4-04](#ms4-04), [MS4-16](#ms4-16): Make the intended discussion-analysis purpose and economic scope concrete. Harel now distinguishes a short Claim assessment from Discussion's two cases and arbiter; overall product prominence remains open.
- [MS4-03](#ms4-03), [MS4-10](#ms4-10), [MS4-27](#ms4-27): Whole-discussion paste is the preferred input interaction to examine; manual comment entry remains a reported source of friction. Source reconstruction, corrections and length limits remain open; screenshot/OCR scope has not been selected.
- [MS4-05](#ms4-05): Clarify the supporting/opposing case presentation, treatment of inflammatory material, access to original sources and the content of the final assessment. Preserve unequal evidential strength and uncertainty without forcing a winner or artificial balance.
- [MS4-07](#ms4-07): The exact redundant introductory block is confirmed. Decide its reduced prominence/location and accurate wording later; no brand-removal decision has been made.
- [MS4-08](#ms4-08): Select and validate an editable Claim example and its entry point.
- [MS4-09](#ms4-09), [MS4-11](#ms4-11), [MS4-15](#ms4-15): Clarification should be a chat-like exchange on the input page before advancing to Claims & evidence. Define readiness, context questions and how answers affect checking, including mixed outcomes and failures clarification cannot resolve. The unimplemented grounding proposal does not settle the final UX.
- [MS4-12](#ms4-12): Determine whether a left menu/history should be included, its contents and the persistence/retrieval behavior it would require.
- [MS4-14](#ms4-14): Remove the Evidence map from Claim's review flow in the eventual implementation, preserving necessary source evidence and relationship information.
- [MS4-16](#ms4-16), [MS4-20](#ms4-20): Replace Claim's unproductive Compare the cases destination with the requested approximately two-sentence assessment; define its evidence, role and behavior for incomplete analysis. The PCE/industrial-production example shows this gap even when individual facts are supported.
- [MS4-17](#ms4-17): Examine the active agents in depth, tracing orchestration, prompts, evidence, output validation and actual failure cases. The initial source trace does not complete this review.
- [MS4-18](#ms4-18): Preserve the independently inspectable subclaim checks Harel tentatively likes; this example is not general factual-checking acceptance.
- [MS4-19](#ms4-19): Investigate why the user's PCE/industrial-production run uses the fixed CPI-growth/unemployment restriction rather than the broader ERE path. The exact profile refusal is recorded; current deployment/configuration and actual resolved IDs remain unverified. Clarify statistical metrics and the distinction between factual, ERE and inference outcomes.
- [MS4-21](#ms4-21): Preserve separate request/result handling while reusing verification code. Later exercise mode switching/cancellation/late responses and decide result retention; current mode switching clears in-memory Claim results.
- [MS4-22](#ms4-22): Explain the existing required-fact gate accurately: a refuted premise can undermine an argument as stated without making its conclusion or all unrelated claims false.
- [MS4-23](#ms4-23): Reconcile Harel's desired positive/negative/no-association information with what ERE actually estimates. No correlation threshold or signed relationship verdict exists in the current diagnostic; modeling choices and uncertainty remain open.
- [MS4-24](#ms4-24): Harel has begun the actual Discussion walkthrough in MS4-27 through MS4-34. Continue reviewing it while preserving shared evidence for both case builders and independent facts for the arbiter. Claim-agent implementation remains deferred.
- [MS4-25](#ms4-25): Resolve the product treatment of no clear main claim, multiple targets and reply-level disagreement; the current contract/classifier uses one main post.
- [MS4-26](#ms4-26): Add the requested discussion-composition overview to later planning: inflammatory comments by side and opinion counts, with overlapping categories, uncertainty, inspectable sources and an honest sample denominator.
- [MS4-28](#ms4-28): Investigate measured stage latency and bounded parallel comment verification; the existing worker uses one active stage per discussion job. No speedup or concurrency setting is established.
- [MS4-29](#ms4-29): Make progress understandable in terms of current work, completed findings and remaining work, with honest handling of partial/failed stages.
- [MS4-30](#ms4-30), [MS4-34](#ms4-34): Discuss what Claims & evidence should keep visible and how its purpose differs from Perspectives; the exact keep/remove list remains open.
- [MS4-31](#ms4-31): Lead Perspectives with the arbiter assessment, followed by the two cases; preserve actual generation dependencies and incomplete states.
- [MS4-32](#ms4-32): Define a few useful, plain-language sentences for each role, supported by inspectable evidence and truthful limits. Review prompts and representative outputs as well as layout.
- [MS4-33](#ms4-33): Make source/citation meaning clear, especially the difference between a participant's statement and evidence that verifies a fact.

## Current stopping point

- `MS4-01` through `MS4-34` remain unchanged. The final batch is recorded as `MS4-35` through `MS4-38`.
- Harel explicitly finished observation collection and authorized the code/test investigation. [The findings report](CODE_REVIEW_FINDINGS_2026-11-30.md) maps all observations to current behavior, tests and decisions. It includes current UI screenshots from offline browser checks, analysis of saved real-provider outputs and fresh controlled probes; it does not claim a fresh live-provider acceptance run.
- Cloud inspection requires renewed authentication. Harel said he would sign in and notify the agent; no successful sign-in was established by that response alone.
- Next conversation: review findings and unresolved choices with Harel, then write the implementation plan when he directs. Application/configuration, experiments and the prior grounding/dynamic-modeling proposals remain unchanged. No fixes, deployment or team approval is implied.

## Closing summary

**Closed November 30, 2026**, following Harel's explicit completion and investigation instruction in MS4-38. The technical report is assistant-authored evidence for his review, separate from his observations.

- **Keep:** the clean white visual design (MS4-13); the product purpose of understanding competing economic arguments and filtering noise rather than forcing a winner (MS4-02–05); inspectable independent factual checks (MS4-18); evidence and attribution behind the cases (MS4-24, MS4-33).
- **Change:** improve the frontend first and verify its behavior (MS4-06); reduce homepage repetition, add a clear Claim example action and make discussion entry easier (MS4-07–10, MS4-27); clarify before advancing rather than end at a generic failure (MS4-09, MS4-15); remove Claim's evidence map and replace its unproductive final step with a short assessment (MS4-14, MS4-16, MS4-20); explain processing, reduce result overload, put the arbiter first and make all three role explanations concise and informative (MS4-29–34).
- **Investigated:** separate APIs/shared verification, factual gates, restricted versus broader ERE mapping, actual statistical limits, discussion classification/target assumptions, serial scheduling, agent prompts/input/output validation, reranker effects and checkpoint loading, and current automated QA. The report distinguishes confirmed behavior, defects, historical results and fresh tests. Investigation does not resolve every product choice or prove cloud parity.
- **Still open:** exact evidence-page contents and navigation/history; thread/screenshot intake scope and attribution review; target selection and mixed/opinion/inflammatory summaries; clarification continuation/partial results; authority of a short Claim assessment; the statistical meaning and uncertainty of desired association metrics; semantic acceptance for agents; measured cloud bottlenecks and effective flags; which fixes belong in MS4 versus later. Harel's further reranker ideas remain unspecified (MS4-37).
- **Subsequent planning:** use this completed audit and the findings as inputs. Preserve the existing proposals and historical evidence. Review scope and tradeoffs with Harel before implementation; do not treat the audit's Finished status as approval of any unreviewed plan or as teammate agreement.

Keep Harel's decisions separate from agent recommendations and any actual teammate agreement.
