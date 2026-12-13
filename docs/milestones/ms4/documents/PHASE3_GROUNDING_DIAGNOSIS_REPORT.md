# Phase 3: grounding diagnosis and real clarification

> **Evidence availability.** The local filenames cited below identify materials outside Git. The [archive guide](../../../../archive/README.md#local-evidence) lists the corresponding public records and their limits.

**Prepared for Harel · November 30, 2026 · Review document, not production implementation**

Baseline: `feat/ms4-frontend-cleanup`, commit `26f6b89cf8ce22f08f473eec8748c59299be50f7`.
The Phase 2 and Discussion paste changes are on that branch. This report, its diagnostics and the updated checklist are local work; nothing here has been deployed.

## 1. Main finding

We should build clarification, but first make the system distinguish **information the user did not provide** from **information our software failed to use**. A generic `no_schema` message currently hides both. Adding a chat panel around that result would often ask the user to compensate for extraction and retrieval defects.

The investigation found concrete work in all three areas:

1. **Fix existing logic:** preserve two predicates sharing source words; stop interpreting ordinary acronyms as explicit FRED identifiers; distinguish model uncertainty from missing information; preserve specific compiler failure reasons.
2. **Recover available context:** use explicitly supplied source context, normalize equivalent date candidates, expand metadata retrieval once when the required definition is absent, then review the meaning against the original source.
3. **Add capability:** persistent, revision-safe user answers and evidence reuse; a real interval comparison for “highest/lowest since.” A clearer prompt cannot substitute for a missing numerical operator.

Harel has agreed with a bounded repair/review layer, unsupported-calculation testing, distinguishing missing context from unsupported calculation, preservation of unaffected evidence, and range comparisons. He also wants this phase to improve the underlying reasoning, not only the interaction. This report records those decisions. It does **not** mark Phase 3 implemented or approve every remaining product choice.

## 2. What was actually checked

| Evidence | Result | What it establishes |
|---|---|---|
| **Today: current grounder replay** of 24 real BLS/BEA excerpts, using recorded real Jev responses | All **57 generated requests matched their saved requests exactly**. All compiled outputs and policies matched. **0/24 eligible**: 18 unresolved selections, five unsupported-scope results, one constructed but rejected interpretation. | These particular grounding failures remain reproducible in today's code with the recorded inputs/answers. |
| **Today: live local production retrieval**, the same 24 raw excerpts | The annotated relevant series appeared in **18/23 labeled cases**. One real-GDI case has no annotated in-catalog answer. All calls completed. | Current candidate availability through `SeriesRetriever` and the running local RAG service, not model selection accuracy. |
| **Today: five descriptive retrieval expansions**, one per labeled miss | **5/5** returned the annotated series. | The missing records are retrievable. This is a promising bounded recovery path, not proof that an automatic planner would formulate or approve these queries correctly. |
| **Today: current extractor replay**, the unemployment compound sentence | Both recorded requests matched; the same overlapping-span exception occurred before retrieval/FRED. | A concrete extraction/representation mismatch persists. |
| **Today: Jev response validation and operation boundary checks** | Valid recorded response accepted; missing/extra answers, wrong probability keys and NaN rejected. Proposed range kind rejected by current `VerificationCheck`. | Existing wire guards work on these controls; the range operation does not yet exist. |
| **Historical November 29: real FRED execution** of ten recovered ordinary checks | Ten supported results at the corresponding original release vintages, with saved observations. | Ordinary numerical execution worked for those recovered plans. These are not fresh FRED calls today. |
| **Historical November 29: alternative Discussion ledger** | Ten development discussions; real providers; simulated answers and selective reuse demonstrated locally. | Useful implementation evidence, with important production gaps described below. |

**Important boundary:** the 24-case baseline directly invokes the production **grounding component**, using a historical lexical retriever over real catalog metadata. It bypasses normal argument extraction and does not use production Chroma/reranking. Today's replay is not 24 newly submitted website failures. Today's live retrieval searches use the raw excerpts; the full pipeline normally searches resolved subclaims. These measurements must not be merged into an end-to-end success rate.

There are **24 authentic excerpts from four releases**, not 24 independent articles. Dates omitted from an isolated quotation can justify abstention; `0/24 eligible` is **not** “0% accuracy.” The report supplies the requested concrete examples while preserving this distinction. A fresh end-to-end provider batch remains an implementation acceptance requirement.

No new paid Jev/Vertex calls or FRED observation requests were made for this report. The saved local Discussion budget diagnostic earlier today showed 191,882/200,000 output tokens used, leaving less than one 8,192-token reservation. That is a dated observation, not a fresh check of remaining budget. This investigation used existing real-model receipts and bounded local metadata searches; it did not reset counters or route around a budget restriction.

**Reproducible evidence:** [run summary and commands](../evidence/phase3-grounding-diagnosis-2026-11-30/README.md), [24 current replay results](../evidence/phase3-grounding-diagnosis-2026-11-30/current-grounder-replay.json), [code and historical receipt hashes](../evidence/phase3-grounding-diagnosis-2026-11-30/replay-manifest.json), [live retrieval results](../evidence/phase3-grounding-diagnosis-2026-11-30/current-local-retrieval.json), [boundary diagnostics and expanded retrieval](../evidence/phase3-grounding-diagnosis-2026-11-30/boundary-diagnostics.json).

## 3. Current flow: where readiness is lost

```mermaid
flowchart TD
    A[Original claim and reference context] --> B[Jev: count, source spans, attributes, relationships]
    B --> C[Validate argument and resolve clause context]
    C --> D[Retrieve actual catalog candidates]
    D --> E[Jev: source, dates, quantities and metric choices]
    E --> F[Jev: calculation and operand roles]
    F --> G[Deterministic compiler and eligibility policy]
    G --> H[ClaimSpec and VerificationCheck validation]
    H --> I[Required observation planning and FRED retrieval]
    I --> J[Deterministic numerical verification]
    J --> K[Factual relationship gates and optional ERE]
```

The main entry point is [ArgumentPipeline](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py). Each eligible statement is checked independently. Extraction may fail before any candidate retrieval. Grounding may fail after the correct series is available. A constructed object may still fail eligibility, contract validation or static observation planning. These stages need separate reporting.

“Ready for FRED observations” should mean: an attributed predicate has a supported and source-faithful interpretation, valid catalog definitions/units, resolved periods, a supported numerical operation, and a deterministic set of required observation keys. It does **not** mean the claim is true, the observations exist, or the provider will respond. A clear false claim must be allowed to reach verification.

Relevant implementation:

- [Argument extraction](../../../../ml/src/antagonist_ml/inference/argument_extraction.py) and [span/response helpers](../../../../ml/src/antagonist_ml/inference/argument_prompts.py).
- [Production retrieval adapter](../../../../services/api/src/antagonist_api/retrieval.py) and [RAG search](../../../../services/rag_api/chroma_store.py).
- [Grounding questions](../../../../ml/src/antagonist_ml/inference/jev_questions.py), [two-stage grounder](../../../../ml/src/antagonist_ml/inference/jev_grounding.py), [compiler and eligibility](../../../../ml/src/antagonist_ml/inference/grounding_compiler.py).
- [Shared models](../../../../packages/contracts/src/antagonist_contracts/models.py), [required observation planner](../../../../ml/src/antagonist_ml/inference/check_periods.py), [numerical executor](../../../../services/api/src/antagonist_api/verification/compositional_verifier.py).

The `verification/operators.py` file is a historical TODO scaffold. The real calculation work belongs in the active executor and observation planner; creating an enum in that scaffold would not implement range verification.

## 4. Synchronize the preparation model with Jev's actual schema

Jev is not currently asked to return an arbitrary `ClaimSpec` JSON object. We send named questions with enumerated criteria. Its answers select those criteria; our code compiles the selections. The provider's current [OpenAPI specification](https://api.typesafe.ai/openapi.json) confirms the named-question/typed-answer interface. A [dated schema excerpt](../evidence/phase3-grounding-diagnosis-2026-11-30/jev-openapi-excerpt.json) is saved with this report.

For example, the real `official-001` date question offered only `none` and `unresolved`. Its recorded answer was:

```json
{
  "type": "choice",
  "choice": "unresolved",
  "confidence": 0.14,
  "probabilities": {"none": 0.43, "unresolved": 0.57}
}
```

There was **no February 2024 option** in that question. Telling Jev to be smarter cannot make it select a date outside the supplied choices. We must first supply defensible context and construct the right candidate set.

Also, `confidence` and selected-option probability are distinct fields. Today's `picked()` uses `probabilities[choice]`; it does not use the provider's separate `confidence` field. Its checks enforce matching answer and criterion keys, finite probabilities, normalization and an argmax selection. The preparation design must name the score it uses. Neither score establishes a numerical claim's truth or a calibrated application error rate.

| Layer | Current contract | Phase 3 requirement |
|---|---|---|
| Source identity | Exact original text; token spans; `Argument` rejects overlapping statements | Stable source and predicate IDs; explicit evidence spans can overlap for distinct predicates. Update producer and shared validator together; do not just relax a frontend check. |
| Jev wire | `model`, `state`, named `questions`; answers keyed identically | Generate bounded questions from the preparation contract. Keep candidate IDs and field meanings stable across proposal, review and compilation. Preserve unsupported/unknown choices. |
| Grounding interpretation | Scope, metrics, dates, literal quantities/units, calculation, comparator, direction, definition fit | Separate supplied, inferred and user-confirmed field provenance; allow multiple predicates per source; record field-specific uncertainty and missing context. |
| Review output | Typed selections and application thresholds | Focused reviews of meaning, ownership and coverage; reject invented quantities, discarded qualifiers and changed negation. Code, not an omnibus model choice, determines readiness. |
| Numerical execution | `VerificationCheck`: compare/cross/value/change, level/yoy, one or two periods | Compile existing operations without changing their meaning. Add a versioned range operation only with full observation planning and numerical tests. |
| API/UI | Independent execution results, often generic `no_schema` | Versioned preparation issues/questions/answers/revision and execution references; exported schemas, generated frontend types and runtime guards must change together. |

**One semantic specification, multiple adapters:** define preparation field names and operation meanings in the shared contract; use those definitions to build Jev questions, validate proposals, compile checks and render the user-facing interpretation. Avoid four separate informal lists of “required fields.” Use semantic fixtures to verify all four agree.

Suggested preparation fields, **not implemented**: `source_id`, `predicate_id`, evidence spans, assertion ownership, metric definition/candidate IDs, operation, target/baseline/range periods, quantity/unit/scale, negation, context provenance, typed issues, question/answer references, revision, and execution fingerprint. The executor accepts a server-validated stored plan, never an unchecked plan posted by the browser.

The proposed repair sequence remains bounded: initial proposal → deterministic validation → one targeted repair/retrieval expansion when justified → focused Jev review → compilation. A repair may correct a plan; it must not rewrite the original assertion to make it true. TypeSafe's own guidance favors small judgments combined with deterministic code over putting an entire workflow into one large choice question. That supports this design, but does not validate our particular prompts. [Provider guidance](https://typesafe.ai/blog/dont-call-it-a-decision-model).

## 5. Findings that should change implementation priorities

### F1. Ordinary acronyms can become false explicit-ID constraints

**Confirmed today.** For “The PCE price index increased 0.1 percent,” live local retrieval returned only `PCE`, a dollar spending series. `chroma_store.search()` treats the leading catalog token as an exact-ID search and returns immediately. The grounding helper also marks `PCE` as an explicit identifier because this longer phrase is not suppressed by its reviewed patterns.

There is a second variation: “Real gross domestic product (GDP)…” is marked as explicitly requesting `GDP`, although the words describe real output. The parentheses can be an abbreviation, not an instruction to use nominal GDP. The compiler correctly refuses a substitution under its current explicit-ID rule; the mistaken constraint was introduced earlier.

**Fix candidate:** distinguish deliberate identifier syntax from an abbreviation in a full economic definition. Coordinate this in RAG search, `explicit_ids.py`, candidate supplementation and eligibility. Preserve intentional requests such as `series id: GDP`; a contradictory deliberate ID should stay an explicit conflict. A short alias patch alone leaves the layers inconsistent.

### F2. Correct candidates are sometimes missing, despite being retrievable

**Confirmed today.** Raw searches omitted the annotated series for cases 008, 015, 017, 018 and 023. One descriptive query expansion per case returned all five. For example, “Real DPI…” did not retrieve `DSPIC96`; “Real disposable personal income monthly” did.

This does not justify selecting the nearest available substitute. The proposed repair should expand acronyms/definitions from attributable context, retain frequency, adjustment and real/nominal qualifiers, then retrieve real records and review them. If the requested definition remains unavailable, report that explicitly. Reranking can reorder candidates; it cannot rescue a definition excluded before ranking.

All returned candidates in today's local probes reported reranking `unavailable`. This is local response evidence, not a new cloud configuration audit and not proof of the underlying artifact cause.

### F3. Compound predicates conflict with the span contract

**Reproduced today with real recorded responses.** “The unemployment rate rose by 0.2 percentage point to 3.9 percent in February” contains an increase and a resulting level. The extractor selects overlapping spans and `statements_from_spans()` raises `Overlapping, reversed or duplicate statement spans`.

The correct fix is two predicate identities with shared source evidence. A rise of 0.2 percentage points and a level of 3.9% are both expressible by ordinary existing numerical operations after the date is resolved. This is not necessarily a new arithmetic feature. Do not ask the user to write two artificially separate sentences.

### F4. Model uncertainty is being mistaken for missing information

The historical alternative planner labels some cases `needs_clarification` even when `missing_fields` is empty. In case 015, `0.1` is explicitly present but the quantity selection scores below the experiment's threshold. Case 014 explicitly states both a dollar and percentage change, yet the selected operation is uncertain. Case 019 chooses the wrong saving series with a high selection score.

**Required distinction:** missing date/meaning → user question; present literal quantity or compound semantics rejected by the model → deterministic extraction/coverage check and bounded repair; unresolved disagreement after repair → honest interpretation-review state. Never ask “what is the quantity?” when the user already supplied it. Do not lower thresholds to turn these cases green.

### F5. Failure taxonomy discards useful information

`eligibility()` converts every non-constructed compiler output into `no_schema`. In addition, `compile_frame()` uses the same `unsupported_scope` branch for non-single scope and calculation `other`, returning only the selected scope as its reason. That is why cases 018 and 024 can say unsupported scope **single**.

Preserve separate typed causes before mapping them into UI messages. An unsupported calculation is not repaired by adding a date. A provider outage is not a request for clarification. A future or missing observation may occur after successful preparation.

### F6. Correct interpretation does not imply calculation support

`VerificationCheck.kind` currently allows only compare/cross/value/change and at most two periods. “Highest since” requires an interval and cannot be represented faithfully by selecting its endpoints. “For the third consecutive month” similarly requires every relevant month. Revision comparisons need two vintages, not simply two dates.

Annualized growth needs special care: if an appropriate catalog series already publishes the requested growth rate, a level check may suffice after definition validation. Otherwise a quarterly level calculation needs an explicitly supported annualization formula. Applying annualization to an already annualized growth series would be wrong. Classify these separately before adding operators.

### F7. Observation vintage is a separate axis

The historical experiment evaluated release claims with their original release vintages. Production normally uses the current analysis vintage; a reference date is not automatically a request for historical-vintage data. An old release can be accurate as published and differ from today's revised observations.

Preserve source publication date, observation period and requested evidence vintage as different fields. Show the evidence policy. Do not interpret a revised-data disagreement as a grounding failure, and do not claim the app automatically fetches/authenticates article context today.

## 6. Worked recovery examples

### A. The inflation headline: two predicates, two different problems

Original: “US inflation hits highest since May after prices climb 3.8% over the last year.”

1. Preserve the exact headline. Inventory **P1:** annual price growth approximately 3.8%; **P2:** that inflation measure is highest over the intended interval. Both may share context and source words.
2. Resolve measure and observation month from genuinely supplied source context. The URL's publication date alone does not establish either. The current project's bare-inflation CPI convention must be visible; it must not silently force a PCE article into CPI.
3. If unresolved, ask a specific question on input, for example: **“Which inflation measure and month is this about? You can paste the article's relevant sentence if you are unsure.”** Offer defensible candidate labels with “I don't know,” not opaque FRED IDs.
4. Store the answer separately with the preparation revision and affected predicate IDs. A source-context suggestion from another commenter is not automatically the original speaker's assertion.
5. P1 can use the existing annual-change machinery. For a price index `I`, the annual rate is `100 × (I[t] / I[t−12] − 1)`. Keep the quoted decimal precision and reviewed rounding policy; do not replace 3.8% with “prices rose.”
6. P2 needs the annual rate at every month in the interval, including the twelve-month lookbacks needed to compute those rates. Define whether the anchor month is included and whether ties count. If wording leaves a material ambiguity, retain alternate readings or ask; do not quietly pick the interpretation that supports the headline.
7. If the interval operation is unavailable, P1 may be ready while P2 is `unsupported_calculation`. A user answer cannot install that operation. After implementation, a missing middle observation must still prevent a complete range verdict.

The historical ledger's simulated answer supplied **PCEPI, October 2026, May 2026**. It obtained roughly **3.844589%** and a supported range under its exclusive-May interpretation. That demonstrates execution under supplied assumptions. It does **not** authenticate the Guardian article or establish that these are the headline's intended choices.

Illustrative interval counterexample, not real observations: May 3.7, June 4.2, July 3.6, August 3.5, September 3.7, October 3.8. Comparing October only with May would miss June and incorrectly support the record claim. This is why range coverage is a mathematical requirement.

### B. Payroll: use known context and preserve the scale

“Total nonfarm payroll employment rose by 275,000 in February.” Without a year, today's replay remains unresolved. With the attached March 8, 2024 employment release context, the target is February 2024 and the monthly baseline is January 2024; do not ask for the year again if it is already unambiguously supplied and bound to this source.

Compile a change in `PAYEMS`, whose observations are in thousands of persons. The historical saved values are 157,533 and 157,808 at the March 8 vintage: `(157808 − 157533) × 1000 = 275000` persons. Metadata supplies the scale; the model must not confuse 275,000 persons with 275,000 thousand persons. This ordinary calculation already exists. If the excerpt arrives alone, the useful question is **“Which year does February refer to?”**

### C. Unemployment: repair decomposition, then check both facts

For the 0.2-percentage-point rise to 3.9%, preserve two checks:

- Change: `UNRATE[February] − UNRATE[January] ≈ 0.2` percentage points.
- Level: `UNRATE[February] ≈ 3.9%`.

They share a subject, target date and source evidence but have different predicates and receipts. A 0.2 **percent relative** increase is a different calculation. Failure of the span parser should trigger a structural repair, not a vague clarification request. If one check is refuted, retain the other result and mark the compound statement's factual limitation; ERE cannot rescue an incorrect premise.

### D. PCE price index: repair retrieval before asking the user

Case 015 names the PCE price index, but the current leading-ID shortcut retrieves spending. The expansion “Personal consumption expenditures chain type price index monthly” returns `PCEPI`. The software should fix the acronym interpretation and candidate search first. Then it can resolve June 2024 from the supplied release context, validate `0.1%`, and compile the May-to-June change. In the old alternative planner the literal quantity was low-confidence, not absent. Ask only for context genuinely missing after these system checks.

### E. “Little changed”: verify the precise part and expose the vague part

Case 005 states a precise 60.1% employment-population ratio and the qualitative phrase “little changed.” The level is independently checkable once dated. “Little changed” is not exact equality, and the phrase provides no numerical tolerance. Preserve that distinction. If a numerical interpretation is necessary, ask **“What size of change should count as ‘little changed’ here?”**, with an option to leave the qualitative part unassessed. Do not force this question before showing the precise fact under an approved partial-review flow.

### F. Saving and GDP: high confidence cannot authorize a changed definition

Case 019's alternative planner selected `PMSAVE` with probability 0.98, whereas the annotated release reading uses `PSAVE`. Both are in today's returned candidates. This is a definition/frequency review problem, not evidence that a high score makes a series correct.

Case 021 can retrieve real GDP and its published growth-rate series today, yet `(GDP)` becomes a nominal explicit-ID constraint. The system should resolve the prose/abbreviation meaning and annualized-rate representation before executing. Supplying an extra date would solve neither error.

## 7. What the earlier experiments proved—and did not prove

### Grounding recovery experiment

The November 29 grounding experiment (`grounding-recovery-2026-11-29/README.md`) separates a source-aware interpretation proposal from deterministic compilation. Its 24 official excerpts and 18 development controls are useful regression material.

The source-aware planner initially marked **1/24** ready. An offline diagnostic then merged probability mass for **equivalent date choices with the same period and granularity**, keeping the chosen period and other gates unchanged. That produced **10 ready, nine requiring calculation support, five labeled clarification**. This was replay analysis, not a fresh inference run or a calibrated improvement in accuracy. The source-context arm also changed retrieval inputs, so it did not isolate a pure prompt effect.

Ten recovered monthly plans were executed using real FRED observations at original release vintages; all ten were supported. Cases 001, 007–012, 017, 018 and 020 are the relevant receipts. The independent range probe checked 486 earlier monthly annual rates. These demonstrate arithmetic feasibility after successful interpretation, not universal recovery.

What to carry forward: candidate normalization before asking Jev; exact quantity/scale preservation; explicit field provenance; retrieval recovery based on definitions; deterministic compilation. What to improve: compound coverage, unsupported-operation taxonomy, false explicit IDs, high-confidence wrong definitions, and distinguishing low confidence from absent context.

### Discussion recovery and alternative ledger

The Discussion investigation (`discussion-recovery-2026-11-29/README.md`) exposed the same failures inside multi-source work: an ambiguous headline, overlapping compound predicates, unresolved reply references and loss of useful work when later work hit a budget boundary.

The alternative ledger (`discussion-ledger-2026-11-29/README.md`) is the stronger implementation prototype: source-owned predicates, a proposal plus focused Jev review, execution receipts, clarification answers and dependency-aware reuse. Its final development run retained 31 predicates across ten discussions: 20 current-data verdicts, seven needing clarification, two unsupported revision assertions, one unavailable future observation and one unendorsed quotation. Simulated answers resolved the seven ambiguous predicates, resulting in 27 current-data checks. These are saved development outcomes, not a general accuracy estimate.

In D04 the simulated answer resolved the unemployment reference and preserved four unrelated checks byte-for-byte with no new FRED requests. D06 preserved three unaffected checks. Those are useful acceptance-test designs for Phase 3.5.

The prototype does **not** provide production Chroma retrieval, authenticated multi-user persistence, concurrent workers, live user interaction, article authentication or ERE integration. Its expanded operators live in the experiment. Its 0.65 review cutoff is uncalibrated. Do not copy the folder into production or import it from production code.

The older [grounding implementation proposal](GROUNDING_RECOVERY_IMPLEMENTATION_PLAN.md) deliberately excluded persistent clarification and range support. It is a dated narrower proposal. The later [execution plan](MS4_EXECUTION_PLAN.md#phase-3--reliable-grounding-then-real-claim-clarification) and Harel's current instructions include both; the old exclusions are not the current Phase 3 scope.

## 8. Typed issues and the correct next action

The names below are proposed contract categories, not existing endpoints or enums.

| Issue | Example | System action | User interaction |
|---|---|---|---|
| `missing_context` | “February” without a year or linked source date | Use attributable supplied context first | Ask for the missing year; retain “I don't know” |
| `ambiguous_meaning` | Unqualified inflation measure; “little changed” | Keep meaningful alternatives; do not guess | Ask only the question that changes the interpretation |
| `interpretation_failure` | Explicit 0.1 rejected; compound predicate lost | Validate literals/coverage, one bounded repair | Explain interpretation could not be completed if repair fails; do not pretend information was absent |
| `retrieval_gap` | Real DPI series missing from candidates | One definition-preserving expansion and metadata validation | No user question if the definition is already clear |
| `unsupported_calculation` | Full interval maximum or cross-vintage revision | Name the missing operation and retain supported checks | Explain the limitation; clarification is not a substitute |
| `unsupported_definition` | Requested real measure absent from supported catalog | Keep requested definition; no nominal substitute | State coverage limit, optionally let the user choose a different claim |
| `data_unavailable` | Missing middle month or future observation | Preserve receipts and exact missing periods | Explain evidence limitation; offer retry when appropriate |
| `provider_unavailable` / `budget_exhausted` | Timeout, auth, insufficient reservation | Stop bounded work; preserve completed facts | Show operational status, not a meaning question |

Classification should be deterministic where the cause is known. It should not depend on asking another model which error category sounds plausible. Multiple issues may coexist on a predicate; resolving one must not erase the rest.

## 9. Clarification, selective reuse and range semantics

**Input flow:** original source → prepare → present one small set of specific questions → apply answers to the expected revision → repair/review affected meanings → execute ready checks → evidence. Keep the user on input while required meaning questions are pending. The partial-review option remains a product decision to show Harel at step 3.6; do not treat it as already approved.

Each question needs an affected predicate, field, reason, source excerpt, supported choices and an answer identity. Free text is context to validate, not an executable query. A vague or irrelevant answer leaves the field unresolved. “I don't know” preserves uncertainty. An answer that changes the claim's meaning beyond the question should trigger a visible revised interpretation, not silent replacement of the original quote.

**Evidence identity:** a receipt depends on the semantic predicate, series definition, transformation, quantity/unit/scale, periods, comparator/tolerance, verifier version, observation identities and vintage policy. Reuse only when those dependencies match. Record the preparation revision separately so a new answer does not force invalidation of every unchanged numerical result.

- Change the month: invalidate checks using that month and their dependent gates/ERE/reports.
- Change CPI to PCE: invalidate both headline checks because both use the measure.
- Change only the interval start: retain an unchanged annual-rate check; recompute range coverage and its dependents.
- Change only discussion focus: recompute stance/cases; retain unchanged facts where their evidence identity is unchanged.
- Receive a late result for an old revision: store it as superseded; never attach it to the current view.

**Range contract:** declare series and transformation, target, start/end boundary, inclusivity, maximum/minimum, tie policy and required frequency. Compute using all exact required observations at a consistent vintage. For annual rates, include the lagged observations for every month, not just the target. Report the competing extreme's period/value and coverage. Missing observations are neither zero nor permission to skip an unfavorable month. Bound interval length and observation cost before executing; an over-limit request needs an explicit limitation.

## 10. Recommended implementation order and acceptance gates

**Planning-reference update, November 30:** Harel requested the revised plan for review before authorizing implementation. The sequence and step references below now match the revised execution checklist: milestone A covers reliable grounding; milestone B covers real clarification and complete range checking. The diagnosis, measurements and 24-case appendix are unchanged.

| Order | Action | Why now | Evidence required before moving on |
|---|---|---|---|
| Before implementation | Harel reviews the revised plan | His request authorizes planning; implementation awaits his go-ahead | Explicit implementation authorization |
| 3.1 | Freeze cases and baseline; reserve unseen examples | Measure meaningful changes and distinguish context from defects | Raw/context variants, expected issues, controls and a bounded fresh baseline |
| 3.2 | Define preparation/predicate/answer contracts and Jev mappings together | Producer, compiler, persistence and browser must agree | Schema exports/guards; shared-span fixture; semantic-field mapping tests |
| 3.3 | Fix acronym/ID handling, compound decomposition, equivalent dates and failure taxonomy | Remove avoidable questions before recovery/UI work | Current failures plus deliberate-ID, false-fact, negation and ownership controls |
| 3.4 | Add bounded recovery and focused review; compile existing operations | Recover available meaning and ask only for genuine uncertainty | Same-input real-provider comparisons; milestone A review before persistent interaction |
| 3.5 | Persist preparations/answers and implement selective reuse together | An answer must not erase unrelated facts or retain stale results | Ownership, restart, revisions, budgets, unchanged receipts and dependent invalidation |
| 3.6 | Connect the real input clarification UI | Meaningful questions now have a durable backend | Browser answer/edit/refresh/cancel and a real continuation; show the partial-review choice |
| 3.7 | Add interval operation across schema, observations, executor and rendering | Complete the headline's second predicate faithfully | Interior maximum, ties, missing period, boundaries, annual lookbacks, false record and cost bounds |
| 3.8 | Run integrated regression/unseen evaluation and review milestone B | Replay and local prototypes do not establish release acceptance | Fresh end-to-end evidence, reuse/invalidation, usage and semantic/factual errors |

The revised 3.5 combines persistence and evidence preservation before the UI in 3.6. Early real-provider checks are part of 3.1–3.4; final integrated acceptance is 3.8. Keep new behavior opt-in until the relevant checks pass. Discussion reuse remains Phase 4; agents and ERE remain separate downstream work. Completing more checks is not sufficient: measure wrong interpretations, unnecessary questions and correct abstentions as well.

**Minimum acceptance matrix:** all 24 real excerpts with and without their explicitly supplied release context; original headline; a clear but false number; two overlapping predicates; explicit-ID/prose conflict; unsupported interval and revision; ambiguous tolerance; quoted versus endorsed fact; pronoun referring to another source; no matching catalog definition; provider/budget failure after one completed check; stale/duplicate answers; unchanged evidence reuse. This is a regression/development suite. Add unseen examples before claiming general improvement.

Report at least: exact predicate coverage, correct definition/period/operation, readiness, incorrect-ready interpretations, unnecessary questions, unresolved meaningful ambiguity, preservation/invalidation, latency and provider usage. Candidate hit rate, model score and completed job count must not stand in for correctness. Keep original-release and current-vintage numerical results separate.

**Remaining concerns:** the 24-case set is highly correlated and mostly needs historical context; a second model review is not independent semantic certification; new operation coverage can increase confident errors; production worker and budget behavior is not demonstrated by the local ledger; a reranker flag change does not fix acronym binding. The highest-value first slice is to remove the demonstrated structural/retrieval errors and establish honest typed readiness, then connect real answers.

## 11. The 24 concrete examples

Each example below has an exact current-code replay receipt and a fresh local metadata search. “Historical recovery” describes the November 29 experimental context-aware diagnostic, not a deployed fix. The proposed action is engineering analysis, not an observed new verdict.

Source groups, checked against the official archived releases:

- **E:** [BLS Employment Situation, February 2024; released March 8](https://www.bls.gov/news.release/archives/empsit_03082024.htm).
- **C:** [BLS CPI, June 2024; released July 11](https://www.bls.gov/news.release/archives/cpi_07112024.htm).
- **P:** [BEA Personal Income and Outlays, June 2024; released July 26](https://www.bea.gov/news/2024/personal-income-and-outlays-june-2024).
- **G:** [BEA GDP, second quarter 2024, third estimate; released September 26](https://www.bea.gov/news/2024/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-and-gdp-0).

The original excerpts and agent-written release-context summaries are separately identified in the machine-readable evidence. The summaries must not be represented as quotations authored by BLS/BEA.

<!-- CASE_CATALOG -->

### 01. official-001 — source E

> Total nonfarm payroll employment rose by 275,000 in February

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing year; supported change operation.
- **Meaning to preserve:** PAYEMS change, January to February 2024, 275,000 persons; preserve the thousands-of-persons conversion.
- **Current local retrieval:** annotated series present; returned `PAYEMS, PAYNSA, ADPMNUSNERSA, ADPWNUSNERSA, USPRIV`.
- **Historical recovery:** `plan_ready`, selected `PAYEMS`. This experimental status is not a new production result.
- **Proposed next action:** Use the linked release month/year. With the excerpt alone, ask which year February refers to. No new arithmetic operator is needed.

### 02. official-002 — source E

> The unemployment rate rose by 0.2 percentage point to 3.9 percent in February

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing year plus overlapping-predicate extraction defect.
- **Meaning to preserve:** Two UNRATE checks: +0.2 percentage points and resulting level 3.9%.
- **Current local retrieval:** annotated series present; returned `UNRATE, CGBD2534, U4RATE, LNS14027662, UEMP27OV`.
- **Historical recovery:** `needs_calculation_support`, selected `UNRATE`. This experimental status is not a new production result.
- **Proposed next action:** Fix shared-span predicate representation, then inherit the source date. Ask for the year only if absent; do not ask the user to split the sentence. The old experimental change_and_level label is not proof that both elementary operations are unsupported.

### 03. official-003 — source E

> the number of unemployed people increased by 334,000 to 6.5 million.

- **Current replay:** `unresolved_selection`; `period`; not eligible.
- **Diagnosis:** Missing period plus compound quantity/level.
- **Meaning to preserve:** Two UNEMPLOY checks: +334,000 persons and approximately 6.5 million people.
- **Current local retrieval:** annotated series present; returned `UEMP27OV, UEMPLT5, UEMP5TO14, U6RATE, UEMP15OV, UNEMPLOY`.
- **Historical recovery:** `needs_calculation_support`, selected `UNEMPLOY`. This experimental status is not a new production result.
- **Proposed next action:** Bind the release period and preserve both quantities, their scales and precision. Ask which period only if the release context is not supplied. A single change check would silently drop the level.

### 04. official-004 — source E

> In February, the labor force participation rate was 62.5 percent for the third consecutive month

- **Current replay:** `unsupported_scope`; `continuous`; not eligible.
- **Diagnosis:** Missing year plus multi-month path requirement.
- **Meaning to preserve:** CIVPART at the stated 62.5% for December 2023, January 2024 and February 2024 under a declared rounding interpretation.
- **Current local retrieval:** annotated series present; returned `CIVPART, LNS11300060, LNS11300001, LNS11300036, U6RATE`.
- **Historical recovery:** `needs_calculation_support`, selected `CIVPART`. This experimental status is not a new production result.
- **Proposed next action:** Resolve the source year, then cover every month with a bounded path check or explicit conjunction of level checks. Two endpoints do not prove three consecutive months. A date answer alone does not add this coverage.

### 05. official-005 — source E

> the employment-population ratio was little changed at 60.1 percent.

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing period plus undefined qualitative tolerance.
- **Meaning to preserve:** EMRATIO level 60.1%, separately from the phrase little changed.
- **Current local retrieval:** annotated series present; returned `EMRATIO, CE16OV, U6RATE, LNS12026620, USPRIV`.
- **Historical recovery:** `needs_calculation_support`, selected `EMRATIO`. This experimental status is not a new production result.
- **Proposed next action:** Use source date for the exact level. Leave the qualitative predicate unassessed or ask what size of change counts as little; never compile it as exact equality by default.

### 06. official-006 — source E

> In February, average hourly earnings for all employees on private nonfarm payrolls edged up by 5 cents to $34.57

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing year plus compound unit conversion.
- **Meaning to preserve:** CES0500000003: +$0.05 per hour and level $34.57 in February 2024.
- **Current local retrieval:** annotated series present; returned `CES0500000003, ADPWNUSNERSA, ADPMNUSNERSA, PAYEMS, AHETPI`.
- **Historical recovery:** `needs_calculation_support`, selected `CES0500000003`. This experimental status is not a new production result.
- **Proposed next action:** Bind the release date, retain both predicates, and normalize five cents to 0.05 dollars. Ask for the year only if missing; unit conversion is the system's responsibility.

### 07. official-007 — source C

> The Consumer Price Index for All Urban Consumers (CPI-U) declined 0.1 percent on a seasonally adjusted basis

- **Current replay:** `unresolved_selection`; `period`; not eligible.
- **Diagnosis:** Missing observation period.
- **Meaning to preserve:** CPIAUCSL relative change from May to June 2024, -0.1%.
- **Current local retrieval:** annotated series present; returned `CPIAUCSL, CPILFESL, PCEPILFE, PCEPI, SUUR0000SA0, CPIAUCNS`.
- **Historical recovery:** `plan_ready`, selected `CPIAUCSL`. This experimental status is not a new production result.
- **Proposed next action:** Inherit June 2024 from the CPI release; ask the month/year only when that context is unavailable. Preserve the explicit seasonal adjustment and decline sign.

### 08. official-008 — source C

> Over the last 12 months, the all items index increased 3.0 percent before seasonal adjustment.

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing target period and incomplete raw retrieval.
- **Meaning to preserve:** CPIAUCNS annual change from June 2023 to June 2024, +3.0%; not seasonally adjusted.
- **Current local retrieval:** annotated series absent; returned `IHLIDXUSTPBAFI, CPIAUCSL, IHLIDXUS, IHLIDXNEWUS, IHLIDXUSTPSOFTDEVE`.
- **Historical recovery:** `plan_ready`, selected `CPIAUCNS`. This experimental status is not a new production result.
- **Proposed next action:** Use source context, expand the all-items CPI definition and retain the adjustment qualifier. Today's raw candidates omitted CPIAUCNS; the descriptive expansion found it. Ask target month/year only if still missing.

### 09. official-009 — source C

> The index for gasoline fell 3.8 percent in June

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing year.
- **Meaning to preserve:** CUSR0000SETB01 monthly gasoline-index change from May to June 2024, -3.8%.
- **Current local retrieval:** annotated series present; returned `APU000074714, GASREGW, APU00007471A, CUSR0000SETB01, GASREGM`.
- **Historical recovery:** `plan_ready`, selected `CUSR0000SETB01`. This experimental status is not a new production result.
- **Proposed next action:** Use the CPI release's year and component definition. Do not substitute a retail gasoline dollar price merely because it ranks higher. Ask which year only if no source context exists.

### 10. official-010 — source C

> The energy index fell 2.0 percent over the month

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing period.
- **Meaning to preserve:** CPIENGSL monthly energy CPI change from May to June 2024, -2.0%.
- **Current local retrieval:** annotated series present; returned `PNRGINDEXM, PCEPILFE, CPIENGSL, PCEPI, T20YIEM`.
- **Historical recovery:** `plan_ready`, selected `CPIENGSL`. This experimental status is not a new production result.
- **Proposed next action:** Bind the release month and energy CPI definition; the broad word energy is not an unrestricted commodity index. Ask which month/year only without attributable context.

### 11. official-011 — source C

> The index for food increased 0.2 percent in June.

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing year.
- **Meaning to preserve:** CPIUFDSL monthly food CPI change from May to June 2024, +0.2%.
- **Current local retrieval:** annotated series present; returned `PFOODINDEXM, CPIUFDSL, CUSR0000SAF11, CPIUFDNS, CPIFABSL`.
- **Historical recovery:** `plan_ready`, selected `CPIUFDSL`. This experimental status is not a new production result.
- **Proposed next action:** Use release context and the food CPI definition, not a global food commodity measure. The correct series is present today; additional ranking alone does not resolve the date.

### 12. official-012 — source C

> The index for all items less food and energy rose 0.1 percent in June

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing year.
- **Meaning to preserve:** CPILFESL monthly core CPI change from May to June 2024, +0.1%.
- **Current local retrieval:** annotated series present; returned `PCEPILFE, PFOODINDEXM, WPSFD4131, CORESTICKM159SFRBATL, CPILFESL`.
- **Historical recovery:** `plan_ready`, selected `CPILFESL`. This experimental status is not a new production result.
- **Proposed next action:** Bind all items less food and energy to CPI through this release. Core PCE is a distinct definition even when both appear in candidates. Ask year/context only if actually absent.

### 13. official-013 — source C

> The food index increased 2.2 percent over the last year.

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved; p1: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing annual comparison period plus definition-review uncertainty.
- **Meaning to preserve:** CPIUFDNS food CPI annual change to June 2024, +2.2%.
- **Current local retrieval:** annotated series present; returned `PFOODINDEXM, CPIUFDSL, PCU311311, IHLIDXUSTPBAFI, CPIUFDNS`.
- **Historical recovery:** `needs_clarification`, selected `CPIUFDNS`. This experimental status is not a new production result.
- **Proposed next action:** Bind release date and annual/adjustment meaning. The experimental planner selected CPIUFDNS but its definition review rejected the fit; investigate that disagreement before asking for information already in the source.

### 14. official-014 — source P

> Personal income increased $50.4 billion (0.2 percent at a monthly rate) in June

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing year plus incomplete compound coverage.
- **Meaning to preserve:** PI dollar change +$50.4 billion and relative monthly change +0.2%, May to June 2024.
- **Current local retrieval:** annotated series present; returned `PI, RPI, PCE, USPRIV, PAYEMS`.
- **Historical recovery:** `needs_clarification`, selected `PI`. This experimental status is not a new production result.
- **Proposed next action:** Retain two predicates and distinguish annual-rate dollar levels from the quoted monthly growth. The experimental planner selected only one change and had operation uncertainty despite no missing fields. Fix coverage; ask year only when absent.

### 15. official-015 — source P

> The PCE price index increased 0.1 percent.

- **Current replay:** `unresolved_selection`; `period`; not eligible.
- **Diagnosis:** Missing period, false explicit ID and retrieval defect.
- **Meaning to preserve:** PCEPI monthly price-index change +0.1%, May to June 2024.
- **Current local retrieval:** annotated series absent; returned `PCE`.
- **Historical recovery:** `needs_clarification`, selected `PCEPI`. This experimental status is not a new production result.
- **Proposed next action:** Repair ordinary PCE acronym handling in retrieval and grounding; today's original query returned spending series PCE only. Expand by definition, validate the explicit 0.1 literal, then bind release dates. Do not ask the user to restate the number.

### 16. official-016 — source P

> Excluding food and energy, the PCE price index increased 0.2 percent (table 5).

- **Current replay:** `unresolved_selection`; `period`; not eligible.
- **Diagnosis:** Missing period plus metric-review uncertainty.
- **Meaning to preserve:** PCEPILFE monthly core PCE price-index change +0.2%, May to June 2024.
- **Current local retrieval:** annotated series present; returned `PCEPILFE, DPCCRV1Q225SBEA, PCEPI, PCETRIM12M159SFRBDAL, PCETRIM1M158SFRBDAL, PCE`.
- **Historical recovery:** `needs_clarification`, selected `PCEPILFE`. This experimental status is not a new production result.
- **Proposed next action:** Use source context and review the full excluding-food-and-energy definition. Keep table 5 as a document reference, not a quantity or date. The old planner had no missing fields but a low metric score; that is not automatically a user-context question.

### 17. official-017 — source P

> Real DPI increased 0.1 percent in June

- **Current replay:** `unresolved_selection`; `metric`; not eligible.
- **Diagnosis:** Definition abbreviation and retrieval gap, then missing year.
- **Meaning to preserve:** DSPIC96 real disposable personal income change +0.1%, May to June 2024.
- **Current local retrieval:** annotated series absent; returned `RPI, STLENI, RTWEXBGS, PCEPILFE, PCU334413334413A`.
- **Historical recovery:** `plan_ready`, selected `DSPIC96`. This experimental status is not a new production result.
- **Proposed next action:** Expand DPI from the supplied source meaning and retrieve the exact real disposable-income measure. Today's raw search omitted it; the expanded query found it. Never replace disposable income with overall real personal income. Ask year only if absent.

### 18. official-018 — source P

> real PCE increased 0.2 percent

- **Current replay:** `unsupported_scope`; `single`; not eligible.
- **Diagnosis:** Calculation misclassification, retrieval gap and missing period.
- **Meaning to preserve:** PCEC96 real consumption change +0.2%, May to June 2024.
- **Current local retrieval:** annotated series absent; returned `PCEPILFE, PCEPI, PCETRIM1M158SFRBDAL, PCETRIM12M159SFRBDAL, MEDCPIM158SFRBCLE, PCE`.
- **Historical recovery:** `plan_ready`, selected `PCEC96`. This experimental status is not a new production result.
- **Proposed next action:** Preserve real expenditures, not prices or nominal PCE. Today's raw candidates omitted PCEC96; the expansion found it. The baseline reports unsupported_scope with reason single, losing the actual calculation failure. This ordinary relative change needs recovery, not an invented new operator.

### 19. official-019 — source P

> Personal saving was $703.0 billion in June

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing year plus wrong experimental metric selection.
- **Meaning to preserve:** PSAVE level $703.0 billion in June 2024 using the release's measure/frequency.
- **Current local retrieval:** annotated series present; returned `PSAVERT, PMSAVE, PSAVE, REVOLSL, TOTALSL`.
- **Historical recovery:** `needs_clarification`, selected `PMSAVE`. This experimental status is not a new production result.
- **Proposed next action:** Use the release period and compare full PSAVE/PMSAVE definitions. Both are returned today; the prior planner's high-confidence PMSAVE selection was wrong against the annotated release reading. Ask year only when absent; a confidence threshold alone is insufficient.

### 20. official-020 — source P

> From the same month one year ago, the PCE price index for June increased 2.5 percent (table 7).

- **Current replay:** `unresolved_selection`; `p0: source date absent or unresolved; p1: source date absent or unresolved`; not eligible.
- **Diagnosis:** Missing year for both annual endpoints.
- **Meaning to preserve:** PCEPI annual change from June 2023 to June 2024, +2.5%.
- **Current local retrieval:** annotated series present; returned `PCEPI, PCEPILFE, PCETRIM12M159SFRBDAL, PCETRIM1M158SFRBDAL, MEDCPIM158SFRBCLE, PCE`.
- **Historical recovery:** `plan_ready`, selected `PCEPI`. This experimental status is not a new production result.
- **Proposed next action:** Resolve the target year from the release and derive the same month one year earlier. Exclude table 7 from numeric operands. Preserve yearly versus monthly growth; no new year-over-year arithmetic is required.

### 21. official-021 — source G

> Real gross domestic product (GDP) increased at an annual rate of 3.0 percent in the second quarter of 2024

- **Current replay:** `constructed`; `confidence; definition; source_unit`; not eligible.
- **Diagnosis:** Definition/explicit-ID conflict and annualized representation.
- **Meaning to preserve:** Real GDP quarterly annualized growth, Q2 2024, +3.0%; evaluate GDPC1 levels or the correctly defined published rate A191RL1Q225SBEA.
- **Current local retrieval:** annotated series present; returned `STLENI, GDPC1, A191RL1Q225SBEA, GDPC1CTM, GDPPOT, GDP`.
- **Historical recovery:** `needs_calculation_support`, selected `A191RL1Q225SBEA`. This experimental status is not a new production result.
- **Proposed next action:** The period is already complete. Fix (GDP) being treated as a deliberate nominal ID, then validate either a published-rate level check or a supported annualization of real levels. Do not ask for a date or annualize a published growth rate twice.

### 22. official-022 — source G

> Current‑dollar GDP increased 5.6 percent at an annual rate, or $392.6 billion, in the second quarter to a level of $29.02 trillion

- **Current replay:** `unsupported_scope`; `multiple`; not eligible.
- **Diagnosis:** Unsupported compound structure with three quantities.
- **Meaning to preserve:** Current-dollar GDP in Q2 2024: +5.6% annualized, +$392.6 billion and level $29.02 trillion.
- **Current local retrieval:** annotated series present; returned `GDP, STLENI, GDPC1, A191RL1Q225SBEA, NYGDPMKTPCDWLD`.
- **Historical recovery:** `needs_calculation_support`, selected `GDP`. This experimental status is not a new production result.
- **Proposed next action:** Bind the release year, retain all three predicates and normalize scales. Separate dollar-level changes from annualized percent growth. Adding only a date or checking only one number cannot verify the whole sentence.

### 23. official-023 — source G

> The personal consumption expenditures (PCE) price index increased 2.5 percent, the same as the previous estimate.

- **Current replay:** `unsupported_scope`; `multiple`; not eligible.
- **Diagnosis:** Compound growth/revision claim and wrong frequency candidates.
- **Meaning to preserve:** Quarterly PCE price-index growth +2.5% plus equality with the previous estimate; annotated price-index series PCECTPI.
- **Current local retrieval:** annotated series absent; returned `PCEPILFE, PCEPI, DPCCRV1Q225SBEA, DPCERE1Q156NBEA, PCETRIM1M158SFRBDAL, PCE`.
- **Historical recovery:** `needs_calculation_support`, selected `PCEPI`. This experimental status is not a new production result.
- **Proposed next action:** Use the GDP release's quarter/frequency, fix PCE abbreviation binding, and recover the quarterly candidate (found by today's expansion). Keep same as previous estimate as a separate cross-vintage predicate; ordinary growth verification does not establish that revision claim.

### 24. official-024 — source G

> Real gross domestic income (GDI) increased 3.4 percent in the second quarter

- **Current replay:** `unsupported_scope`; `single`; not eligible.
- **Diagnosis:** Real-versus-nominal definition unavailable in the annotated catalog set; annualized calculation.
- **Meaning to preserve:** Real GDI annualized change in Q2 2024, +3.4%; no annotated supported series ID in this frozen experiment catalog.
- **Current local retrieval:** annotated series no annotated supported ID; returned `STLENI, GDI, GDPC1CTM, GDPC1, A191RL1Q225SBEA`.
- **Historical recovery:** `needs_calculation_support`, selected `GDI`. This experimental status is not a new production result.
- **Proposed next action:** Do not substitute nominal GDI or GDP. Verify catalog coverage and representation first; report a supported-definition limit if unresolved. The complete source period can be inherited, but asking for dates cannot supply the missing measure. This does not claim FRED globally lacks real GDI.
