# Proposed MS4 grounding recovery implementation

> **Evidence availability.** The local filenames cited below identify materials outside Git. The [archive guide](../../../../archive/README.md#local-evidence) lists the corresponding public records and their limits.

**November 30, 2026. Plan for review; implementation has not started.**

Baseline: `95c8ec376568dba8a514045e1c4b651d6b41eb9b`. This proposal adds a bounded, source-linked planning step to the existing application. It targets ordinary numerical claims and compound statements in both Single claim and Discussion, while retaining the numerical verifier, retrieval service, discussion job store, existing screen layout and evidence-backed report roles.

The central change is to distinguish **what a person asserted**, **which calculation would test it**, and **whether enough information exists to execute that calculation**. A missing date should become a specific question. A second assertion in the same sentence should become a separate check. Neither should discard an unrelated completed result.

The implementation should be developed on an isolated branch and enabled locally behind a configuration flag. Publication and deployment remain separate decisions. This plan does not replace the original MS4 plan or change team assignments.

The [MS4 deadline](https://harvard-iacs.github.io/2026-AC215/milestone4/) is December 1 at 10 PM Eastern, which is December 2 at 5 AM in Israel. Reserve the final submission period for the tested `milestone4` commit, Canvas submission and presentation preparation.

## 1. Evidence and the integration boundary

The grounding investigation (`grounding-recovery-2026-11-29/README.md`), discussion investigation (`discussion-recovery-2026-11-29/README.md`) and working prototype (`discussion-ledger-2026-11-29/README.md`) establish development evidence, not application acceptance. The prototype exercised ten discussions and 35 sources; its clarification answers were simulations. Its lexical retrieval and independent JSON store must not be mistaken for production RAG and job persistence.

Current code imposes three relevant constraints:

| Boundary | Current behavior | Required change |
|---|---|---|
| Argument extraction | Both `statements_from_spans` and `Argument.check_references` reject overlapping spans. | Give predicates distinct identities while allowing their exact supporting source text to overlap. |
| Numerical execution | Each statement maps to one execution and at most one numerical result. | Keep that relationship: represent each independently testable predicate as a statement. Do not introduce a second nested execution system. |
| Discussion attribution | Classification and argument extraction independently choose spans; binding requires exact equality. | Classify and verify the same planned propositions. Continue validating exact source text and ownership; do not replace binding with fuzzy matching. |

The existing [argument pipeline](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py) retrieves candidates and calls the grounder per statement. [DiscussionEngine](../../../../services/api/src/antagonist_api/discussion/engine.py) calls that pipeline independently for each source. A planner added only after `no_schema` would leave extraction crashes, missing predicates and duplicate extraction in place. The proposed feature therefore replaces the interpretation preparation stage in its enabled mode, while reusing factual execution.

## 2. Scope of the first implementation

Include these capabilities as one coherent change:

1. One bounded proposal for the submitted argument or discussion, followed by typed validation and Jev review. Discussion context is available for interpretation, but every predicate remains owned by its original source.
2. Independent predicates for a compound statement, with exact source evidence and a readable interpretation for each predicate.
3. Production metadata retrieval, with one bounded recovery round when the required measure is absent or ambiguous.
4. Compilation into the currently supported `compare`, `cross`, `value` and `change` checks, including existing level/year-over-year transformations and unit handling.
5. Specific unresolved-field questions and distinct unsupported, provider-error and budget/deadline states.
6. Preservation of completed facts when a later numerical check or report call fails within the permitted lifecycle.
7. The existing UI layout, with interpretation and clarification information added to the existing claim/source cards.

Keep the following outside this change: new range/path/annualization/negation operators; historical-vintage comparison; automatic article fetching; authenticated speaker identity; ERE model changes; reranker training; a new job database; persistent question-answer sessions; selective reruns of individual checks; and a new overall discussion verdict.

**Consequence for the original headline:** once its measure and observation period are explicit, the year-over-year percentage can be checked. “Highest since May” remains a separately retained, unsupported range predicate in this first application release. It must not be reduced to an endpoint comparison or silently removed. Full headline verification would require a separate range-operator change.

## 3. Proposed processing flow

### Retrieve and propose

Use the current `SeriesRetriever` and real catalog metadata. Retrieve up to ten ranked candidates per source, retain existing exact-ID/definition lookup behavior, deduplicate by series ID and cap the combined planner inventory at 60 records. Prioritize explicitly referenced valid IDs when applying that cap, and retain a visible retrieval-limit issue if required definitions cannot fit. Preserve geography, population, seasonality, frequency, units and index/rate distinctions in the metadata supplied to the planner; enforce the transport's total prompt-size bound as well.

The planner receives original source text, source IDs, reply links, the request's time context and the retrieved metadata. It returns a bounded proposition inventory, proposed interpretations, cited context, unresolved fields and proposed within-source relationships. It receives no observation values, expected answers or evaluation annotations.

For missing candidates, allow one recovery round with at most one additional search per affected source, built from that source's explicit definition and quoted context. A query expansion is a search proposal, not permission to substitute another metric. Only returned, validated catalog records can be selected. Preserve ambiguity when several definitions remain plausible; do not automatically choose CPI for bare “inflation.”

Use the existing configured Vertex model for free-form proposal and Jev for focused semantic review. Give the planner independent configuration so it can operate when discussion synthesis is disabled. Reuse or factor the existing bounded generation transport, authentication and accounting; do not copy the experimental direct HTTP client into production.

Allow at most two planner calls for the entire request: the initial proposal and one repair incorporating structural feedback or the bounded retrieval expansion. No recursive repair loop and no automatic transport retry. Provider failure remains a provider failure; it does not produce guessed facts or silently switch interpretation methods.

### Validate meaning before execution

Each proposed predicate needs:

- A source ID, a stable ID within the frozen plan, and exact source offsets/quotes.
- A separate readable interpretation; generated interpretation text is never represented as a verbatim quotation.
- Assertion type, quotation/endorsement status and explicit negation.
- Metric candidates, operation, transformation, dated periods, quantity, unit/scale and their supporting source/context references.
- Either an executable interpretation, named unresolved fields, an unsupported operation, or an explicit extraction/review issue.

Validate quotes and source ownership in code. Check quantities and precision against source literals; validate dates/calendars, metric definitions, units and compatible operations. A structurally valid Pydantic model is not sufficient evidence of grounding.

Jev reviews literal meaning, ownership and predicate coverage. It must distinguish a faithful interpretation of a false assertion from a bad interpretation. For example, an explicitly asserted index level must reach numerical checking even when the author incorrectly inferred it from a percentage change. Low-confidence meaning or coverage becomes a visible review issue; it does not authorize dropping an assertion. The experiment's 0.65 cutoff is a starting heuristic requiring evaluation, not a calibrated accuracy guarantee.

Use same-source explicit context when its relationship to the predicate is established. Other participants' context may be suggested, but it must remain unconfirmed until the user clarifies the intended source. Do not treat the submission date as an observation date, or an observation date as a publication/vintage date.

### Compile and execute

Add a deterministic adapter from validated plans to the existing `ClaimSpec` and `VerificationCheck`. Reuse the current eligibility, metadata, observation-period and numerical-verification rules; the adapter must not bypass compiler protections merely because the model supplied complete-looking fields.

Keep one execution record per predicate and the current result-ID mapping. Preserve non-numerical, hypothetical, uncertain, quoted and unsupported material as explicitly unverified records. Keep the existing bounds of six propositions per source, five discussion sources, 240 source tokens and 600 discussion tokens; exceeding a bound must produce visible overflow/coverage information before making paid calls.

Retain existing factual gates and ERE eligibility for validated within-source relationships. Relationship extraction/review must consume the same proposition IDs, with source-supported connectives. Unresolved links remain unresolved; removing or inventing links to make the planner fit is not acceptable. Do not introduce cross-speaker ERE relationships in this change.

Use the production observation client and its consistent acquisition/vintage policy. Label evidence as current revised data with its actual vintage. If the user specifically asks about an original release, explain that this first version cannot establish that historical-vintage question.

### Use the same plan in Discussion

Add a bounded `plan` checkpoint before the current per-source classification/verification stages. Store validated proposal state and its provenance in the existing repository, using the existing owner, lease, revision and size guards.

The classification stage reviews source-level stance/content and the supplied planned propositions, rather than extracting another set of spans. The verification stage consumes the reviewed plan for that source through a shared `analyze_plan` entry point. Single claim uses the same preparation and execution code through `analyze`.

Create factual bindings only for reviewed, self-asserted propositions with exact source evidence. The initial Vertex ownership proposal is not sufficient. Update citations, source projection and report generation to consume those same IDs. Existing support/oppose/arbiter roles remain; unresolved facts must remain unresolved in their prose.

## 4. Contracts and UI behavior

Proposed contract versions are analysis `0.11.0`, argument `argument-1.1` and discussion `discussion-1.1`. These are planned version bumps, not current capabilities. Follow the [contract guide](../../../../packages/contracts/README.md), including model authority/re-exports, exported schemas, generated TypeScript, runtime guards and stored-job compatibility.

The minimal transport additions are:

| Record | Proposed addition or rule |
|---|---|
| Statement | Optional readable `interpretation`; original `text/start/end` remain exact evidence. The new argument version permits shared/overlapping evidence. Distinct IDs and distinct predicate meanings are required; overlaps alone do not imply duplicates. |
| Statement execution | Typed grounding issues with a category, affected field, user-facing question and optional candidate/context references. Distinguish ambiguity, unsupported capability, extraction/coverage issue and execution failure. |
| Grounding provenance | Planner/reviewer identities and versions, selected retrieval evidence, and the interpretation mode. Do not label a Vertex-assisted result as Jev-only. |
| Internal job checkpoint | Versioned frozen plan, validation/review receipts and candidate metadata needed to reproduce binding and compilation. It contains no credentials or answer labels. |

Keep the one-statement/one-execution/one-result invariant and existing request routes. Make old stored responses readable under their original rules; do not relax old overlap validation retroactively. New responses use the new schema consistently, even when the interpretation feature flag is off. The flag selects the method, not an unannounced wire format.

In existing cards, show the original quote, its proposed interpretation and either a numerical result or an actionable issue. Example: “Which price measure does inflation mean here?” and “Which year and observation month does this refer to?” Suggestions must identify where they came from and must not be silently accepted.

**Clarification in this scope uses Edit and recheck.** Focus the existing edit control on the relevant source and show the missing fields. The user supplies the meaning explicitly in the revised input and submits a new analysis/job. Retain access to the previous result until the new submission succeeds, and label old/new revisions so stale results cannot appear current. This provides a usable recovery path without introducing a new answer API or mutating immutable jobs. It does rerun work; the prototype's selective resume is deferred.

## 5. Budgets and partial results

The current job budget allows three generation calls, already used by support, oppose and arbiter. Adding a planner without changing this policy would make later stages fail.

For the enabled mode, propose a maximum of **five total generation calls per discussion: two planner slots and three report slots**. An unused repair slot stays unused. Keep durable reservation/actual-usage accounting, token ceilings and uncertain-call handling. Measure complete-job usage before accepting the policy; do not silently increase daily limits or token caps. Single claim needs its own equivalent bounded control adapter.

Proposed planner transport limits are 60 seconds per attempt, at most 8,192 output tokens and an explicit low reasoning setting, within the remaining stage/request deadline. These are initial configuration limits to validate with real provider behavior. Use one focused review batch per source, with bounded relationship review where required; avoid recreating the current sequence of small extraction calls.

Catch an ordinary per-check failure without discarding earlier facts. When no budget remains to start the next check, return the accumulated results and explicit unexecuted records. In Discussion, distinguish `JobError` budget exhaustion from cancellation, stale leases and deadline expiry; a generic catch must not permit stale workers to write.

Finish verification before the durable deadline, reserving a small commit margin. `JobRepository.complete` currently discards output received after the job/stage deadline, so an in-memory partial return alone is not a persistence guarantee. Test the actual runner/repository path. Preserve already committed source results on later failure. Mid-stage process-crash recovery of individual predicates remains outside this change; do not advertise it as implemented.

If planning fails before a valid plan exists, retain every input source and the failure reason. Do not label an empty plan “no claims,” invent placeholders with factual verdicts, or continue report generation as though verification succeeded.

## 6. Implementation sequence and checkpoints

| Step | Work and main files | Exit condition |
|---|---|---|
| 1 | Freeze regression inputs and target contract shapes. `packages/contracts/src/antagonist_contracts/{models,argument,discussion}.py`; schema/export consumers. | A compound sentence is represented as two exact-source predicates, validates end to end, and renders distinctly. Old records remain readable. |
| 2 | Add the planner/schema/compiler adapter in `ml/src/antagonist_ml/inference/`; bounded provider integration in `services/api/src/antagonist_api/`. Reuse `retrieval.py` and the existing verifier. | One live Single claim request returns both compound checks. A second input produces specific unresolved-field questions. No experimental imports. |
| 3 | Wire the shared plan into `orchestration/argument_pipeline.py`, `discussion/engine.py`, `orchestration/verification_context.py`, and the existing `jobs/` stage/budget/version policy. | Discussion uses one proposition inventory. A later check/report failure preserves earlier completed facts through the real repository. |
| 4 | Update frontend generated contracts/guards and existing `ArgumentWorkspace`, `DiscussionResultView` and workspace state. Update citation/report payload consumers. | The browser shows separate interpretations and questions, preserves attribution and supports edit/recheck without stale-result confusion. |
| 5 | Run production-path validation, update current component guides and capture release evidence. | Candidate passes the gates below on its exact commit; matching API/frontend artifacts are available for a subsequent release decision. |

Use proposed flag `GROUNDING_PLANNER_MODE=legacy|bounded`, default `legacy` until acceptance. Include mode, prompt/schema/model identity and budget policy in job configuration fingerprints. Do not resume an old job under a different planner configuration.

Treat this as roughly one focused implementation day plus validation time, not a prompt-only patch. Inspect the first contract/rendering checkpoint after about two hours. If that boundary cannot be completed cleanly, stop expanding scope and revise the plan. Freeze code in time for the MS4 submission package and rehearsal; do not consume the final hours on an unvalidated rewrite.

## 7. Required validation

### Development regressions

Replay the ten experimental discussions through the actual API and production RAG configuration. They are regression cases, not unseen evaluation. Require:

- Both the change and resulting level in the compound unemployment sentence are retained and independently checked.
- All four explicit predicates in the ambiguous-reply discussion survive; the two ambiguous predicates ask for clarification rather than inheriting another person's assertion.
- Source/quotation ownership is preserved, and a false but clearly stated index level reaches factual refutation.
- Unsupported range, path, revision and other out-of-scope predicates stay visible. Experimental operator successes are not counted as application successes until those operators are separately integrated.
- An edit with explicit measure/dates resolves an ordinary supported calculation; provider, budget and data failures remain distinct from ambiguity.
- Relationship factual gates and eligible existing ERE cases retain their established behavior.

### Fresh semantic evaluation

Prepare 20 new requests before tuning the integrated path: 12 clear cases using supported operations, four context/clarification cases, two unsupported-operation cases and two quotation/opinion/ownership cases. Include both flows and several economic measures. Have another person review the expected predicates, meanings and allowed outcomes before scoring; proposed reviewer is Martin, subject to availability. Do not tune against the frozen independent acceptance candidate.

Run the current method and candidate with the same source inputs, reference clocks, retrieval configuration and observation vintages. Record source preservation, predicate coverage, metric/period/unit/operator accuracy, verdict agreement, appropriate clarification, latency, provider usage and errors separately. A safe abstention is not counted as a correctly grounded factual result.

Proposed release gates for this small set:

- No factual verdict with a wrong owner, measure, period, transformation or unit.
- Every annotated predicate is accounted for as checked, unresolved, unsupported or an explicit extraction failure; no silent disappearance.
- At least 10 of the 12 clear supported-operation cases have complete correct interpretations and results, with no regression on cases the baseline gets right.
- All four genuinely ambiguous cases identify the relevant missing information without inventing it; unsupported operations and quotes are not presented as false economic facts.
- All requests reach an explicit outcome within the configured bounds. Real provider outages remain failures in the denominator.

These are proposed engineering gates for the release candidate, not a claim of general accuracy. Use separate evaluation storage and a declared aggregate provider-call/spend cap, while keeping per-job policies aligned with the candidate. Record any evaluation-only daily-limit differences.

### Automated and browser checks

Add meaningful tests for overlapping source evidence, distinct predicates sharing text, literal-number/context provenance, invalid candidate IDs, missing years, ownership, false-assertion review, unsupported operators, generated-schema drift, cancellation/stale leases, budget exhaustion after a successful check, configuration revisions and previous-result preservation during edits.

Run the relevant existing API/ML/contracts/discussion suites, then frontend checks and pinned browser/integration tests. Follow [CONTRIBUTING.md](../../../../CONTRIBUTING.md) and [tests/README.md](../../../../tests/README.md): `just lint`, `just test-lanes`, applicable Docker lanes, `npm run check`, `npm run audit:check`, browser checks and backend coverage. Regenerate shared schemas/types together. The exact release commit must pass CI; use the existing 50% backend floor without treating coverage as semantic accuracy.

Verify the configured one-command local startup on another machine and capture a real browser-to-provider demonstration. No fixture or prototype-only run substitutes for this application check.

## 8. Rollback and release decision

Keep the legacy interpretation path available under the same new-compatible application build. Turning the flag off should restore the prior method while retaining readable old and new results. Test that rollback explicitly, including jobs admitted under each configuration. A full binary rollback also needs a stored-record compatibility plan; do not simply point an old worker at new-version jobs.

Reject promotion if the candidate invents context, loses assertions, weakens attribution, breaks factual gates, or cannot complete within its budgets. Preserve its branch and evidence for later work. Do not compensate by removing failing cases or presenting only handpicked examples.

After approval of this plan, begin with Step 1. Integrating the validated slice into `main`, deploying it and freezing the submission identity are subsequent actions, not part of this planning change.
