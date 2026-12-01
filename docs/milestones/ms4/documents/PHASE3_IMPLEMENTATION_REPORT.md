# Phase 3 implementation and validation — November 30, 2026

**Status: implemented locally for review; Phase 3 acceptance is NOT complete.**
The durable Claim workflow, clarification UI, selective evidence reuse and full
range executor are connected. The bounded live evaluation found unresolved
review-policy failures. Keep the feature opt-in; do not promote it to the cloud
or treat the implementation as an accepted replacement for the existing route.
Nothing in this report records Harel's acceptance, a commit, push or deployment.

## Integration and deployment verification follow-up

Rechecked November 30 at Harel's request. This is **Phase 3 of the MS4 execution
plan**, not the historical Milestone 3 deliverable.

| Question | Verified answer |
|---|---|
| Does Claim use the new preparation flow? | Yes, when `CLAIM_PREPARATION_ENABLED` is enabled. `Workspace.tsx` selects `PreparationWorkspace`; its API queues the distinct preparation worker. The default remains off. |
| Do Discussion comments use it too? | **No.** `discussion/engine.py` constructs `ArgumentPipeline` and calls `pipeline.analyze(source.text, execution_context=...)`. It does not call `PreparationEngine`. Shared retrieval/compiler fixes affect the old path, but durable clarification and bounded preparation are not integrated there. That is Phase 4. |
| Are the production containers buildable? | Yes: the actual API and Nginx frontend `runtime` targets build. API imports/app initialization and frontend `/healthz` passed. A README formatting error initially blocked the frontend gate; formatting was corrected and the full gate/build then passed. |
| Are the deployment definitions validated? | Existing API Pulumi type checks and four mocked tests pass. Web Pulumi/Hosting tests pass 18/18 with locked dependencies in Linux Node 22. These tests do not provision or validate cloud IAM. |
| Can the new feature be enabled in the cloud now? | **No.** Pulumi has no Claim preparation switch/worker/dispatch wiring. Its current private worker serves Discussion stages; preparation's local entrypoint polls its own namespace. Enabling only the API flag would leave work without its intended cloud execution path. |

Fresh focused backend checks passed **16/16**, including preparation ownership,
revision/budget/reuse behavior and the existing Discussion HTTP-to-persisted-
facts/cases/arbiter/restart integration. Providers are controlled in these tests;
this is not new live grounding acceptance. The headline and live-reuse acceptance
gaps described below remain open. No paid model batch was added in this review.

Cloud enablement still needs an authenticated preparation execution/dispatch
path, consistent API/worker configuration, worker credentials/IAM, recovery and
retention verification, Pulumi resources/switches and an authenticated hosted
answer-to-evidence test. Existing Firestore adapters provide a foundation; local
Compose overlays do not deploy those resources. Do not simply turn on the flag.

Windows Node 24.3.0 crashed in two expected-error Hosting subprocess tests
(exit 3221226505 rather than 1). All 18 tests passed in the native Linux Node 22
environment used for deployment-style verification. An initial Linux run against
Windows-mounted dependencies also timed out and was stopped; the final run used
a fresh locked Linux installation. Neither failed attempt was counted as passing.

Logs: [API runtime](../evidence/phase3-implementation-2026-11-30/api-runtime-readiness.log),
[frontend runtime after formatting fix](../evidence/phase3-implementation-2026-11-30/web-runtime-readiness-fixed.log),
[Linux web infrastructure tests](../evidence/phase3-implementation-2026-11-30/web-pulumi-readiness-native-linux.log).
This review did not push, deploy, change Pulumi resources or implement Phase 4.

## What changes for a user

1. Submit the original claim on the input page. Preparation runs in a separate
   worker while the page shows its status.
2. When a date or other meaning is missing, answer there. The original quotation
   stays unchanged; the answer is separately attributed context.
3. Choose **I don't know** to retain the unresolved issue without another paid
   model attempt, or **Review available evidence** when some checks are ready.
   Harel explicitly approved the latter choice.
4. Execute the server's reviewed numerical checks. Each result has its original
   quote, interpretation, calculation, observations, source and acquisition date.
5. Refresh or reopen a saved preparation URL to retrieve the durable session.
   Another owner's session remains inaccessible. Expired sessions require a
   new submission; they are not silently rerun.

Discussion continues on its existing route. Reusing this preparation workflow
for Discussion belongs to Phase 4. Supporting/opposing/arbiter redesign remains
in its later phase; this Claim increment does not invent a synthesis agent.

## Exact pipeline and boundaries

`source + attributable context → real metadata retrieval → Gemini proposal →
Jev field/coverage/link review → deterministic compilation → ready checks or
typed issues → explicit execution → FRED → exact numerical verification →
factual gates → existing optional ERE adapter`

- **Gemini/Vertex proposes; Jev reviews.** They are separate providers/accounts.
  This provisional hybrid has not been established as the final architecture.
  No experiments or golden annotations are imported by application code.
- Jev reviews metric definition, periods, quantity, operation, ownership and
  context, plus coverage and reasoning links. Shared Pydantic contracts produce
  exported JSON schemas, generated browser types and runtime guards.
- The proposal may overlap source spans for distinct predicates. A change and
  its resulting level are two assertions; shared words do not require deleting
  either. The legacy argument version retains its older rules.
- Literal quantities cannot be corrected to what a model thinks is true.
  Complete dates must also be anchored in the source or linked context.
  A unanimously approved remembered year cannot authorize FRED reads.
- One preparation attempt has one proposal and at most one repair. Manual
  retries are bounded to three per session and retain all original usage;
  eight generation calls per session still cap the combined work. A failed
  internal preflight consumed one of the headline's retries; it is retained.
- RAG candidates are real returned metadata. Relevance is not a truth score.
  The tested RAG service reported the reranker unavailable because of the
  existing manifest incompatibility; this work did not promote a reranker.

Issue categories distinguish missing context, ambiguous meaning, interpretation
failure, retrieval gaps, unsupported calculations/definitions, missing data,
provider failure and budget exhaustion. Only genuine missing meaning/context
generates a user question. A revision operation is not disguised as a request
for a date. Some current terminal statuses still read `failed` even when their
typed predicate issue is a correct unsupported-operation abstention.

## Durable API, worker and evidence reuse

New owner-protected `/api/v1/preparations` routes provide capabilities, create,
read, answer, execute, cancel and explicit retry. HTTP handlers acknowledge
work; `python -m antagonist_api.preparation.runtime` consumes the separate
pending-work records. Legacy Discussion workers do not consume those states.

The repository reuses transactional SQLite/Firestore adapters in a separate
namespace. Idempotency keys, expected revisions and expiring leases prevent
duplicate application-authorized work and reject stale publication. Waiting for
an answer releases processing capacity. Sessions expire after 24 hours, with
16 retained sessions per owner and 512 indexed sessions globally. Serialized
documents retain the existing 700 KB store bound. SQLite's existing local
Discussion worker purges expired documents; without that worker, expiry is
logical until the store's purge/retention process runs. Cloud TTL/worker
deployment for this new namespace has not been validated.

Provider reservations and measured usage are cumulative across preparation,
answers and execution. Uncertain calls retain reservations. Ordinary daily
admission/usage is shared with Discussion; simultaneous active-session limits
are separate. Sessions allow at most 32 Jev calls, eight generation calls,
256 FRED requests, 250,000 input tokens and 65,536 output tokens. Validation
allowances are injected only by explicit local scripts; normal defaults remain.

An execution fingerprint includes source, exact evidence span, interpretation,
metric/check/quantity/scale/periods/ties, catalog/compiler/verifier identity and
pinned acquisition/vintage policy. It excludes the preparation revision:

- An answer first removes current receipt associations and derived assessments.
- A freshly reviewed, genuinely identical check may reattach its old receipt.
- Changed checks cannot reuse receipts. Old receipts remain historical.
- Each completed fact is persisted before later work can fail.
- Factual gates and optional ERE context are recomputed from current facts.
  The existing bounded ERE adapter preserves facts if statistics are unsupported
  or unavailable. This is integration of that adapter, not ERE model redesign.
- There is no Claim synthesis/report job here, so no report budget to reset or
  stale report prose to reuse. Phase 4/agent work must retain this boundary when
  it introduces those downstream jobs.

Controlled repository/HTTP tests demonstrate reuse and invalidation after an
answer, restart, partial failure, cancellation, stale revisions, ownership,
capacity and uncertain/over-limit usage. **Meaningful live receipt reuse after
clarification is not yet demonstrated:** the selected live claims did not have
an independent completed receipt before answering.

## Full interval calculation

`range_high` and `range_low` use two boundary periods and expand the entire
inclusive monthly or quarterly interval, with an explicit allowed/strict tie
policy. Limits are 2–120 comparison periods. Year-over-year transformed checks
also require every corresponding prior-year observation. Contiguous requests
are grouped to avoid one HTTP request per month; every required returned date
is still validated. Missing interior values cannot become zero or be skipped.

The executor compares the final period with all preceding values, using exact
rational arithmetic. Its explanation records interval coverage, the competing
extreme and its dates. A complete consecutive list emitted by a model may be
canonicalized to its two boundaries; sparse, duplicate or out-of-order lists
are rejected. This normalization does not turn a range into an endpoint check.

Ten numerical tests cover high/low, strict/allowed ties, an interior extremum
that defeats endpoint comparison, missing observations and annual lookbacks.
The headline's **live end-to-end range acceptance remains blocked at review**;
these numerical tests are not evidence that the headline reached FRED.

## Fresh live evidence: 11 sessions, with every attempt retained

The approved [integrated batch](PHASE3_INTEGRATED_VALIDATION_BATCH.md) ran actual
HTTP routes, the durable store/worker, local production RAG, real Jev,
Gemini/Vertex and FRED. Answers below were explicitly **simulated test answers**.
Raw prompts, reviews, candidates, observations, usage and timing are under
[integrated-live](../evidence/phase3-implementation-2026-11-30/integrated-live).
This is local execution, not cloud acceptance.

| Input | Latest observed outcome | Assessment |
|---|---|---|
| Original inflation headline | Asked for context; answer stored; final attempt blocked both predicates | Release blocker: review threshold/context handling; no FRED evidence for the range |
| Unemployment rose 0.2 points to 3.9% in February, without year | Asked for year; February 2024 answer; level supported, change blocked | Real answer-to-evidence path works, but avoidable partial outcome remains |
| Same unemployment compound claim with February 2024 supplied initially | Both change and level supported | Concrete recovery versus original route's extraction failure |
| Unemployment was 95% in April 2020 | REFUTED from FRED's 14.8% observation | False assertion preserved and checked; original route also refutes it |
| January unemployment revised in the February release | Unsupported revision operation retained, no facts | Correct scope boundary; also has period-review friction |
| Reserved 01: industrial production change and resulting level | Initial run failed on catalog metadata handling | Implementation failure; repaired generically, reserved case not replayed |
| Reserved 02: fed funds higher than unemployment | Cross-series operation unsupported; no facts | Abstention retained |
| Reserved 03: largest retail-sales monthly growth since March | Proposal truncated; no facts | Provider/output-limit failure, not evidence of an ambiguous-claim success |
| Reserved 04: real disposable income did not fall | Negation unsupported; no facts | Abstention retained |
| Reserved 05: egg price | Metric/quantity/operation/context review blocked | Unresolved interpretation, not a successful verification |
| Reserved 06: women's participation rate | Retrieval/definition/context unresolved | No substitute population or metric used |

Across the **11 distinct sessions**, the latest attempts produce evidence in
3/11: two fully executed sessions and one partial session. Eight produce no
factual receipts. All six reserved inputs ran exactly once; none produced a
factual receipt. This is not a 27% accuracy claim, nor proof that every refusal
is correct. There are 16 recorded preparation attempt summaries because three
development cases received explicit corrective retries. Reserved results were
not used as new prompts, labels or tuning targets.

The first raw-February run guessed 2024 and was incorrectly ready. Its FRED
results do **not** make that grounding acceptable. The deterministic date guard
now rejects that behavior; the corrected session invalidated those receipts
and asked for the year. Raw historical files remain as evidence of the defect.

Two fresh [original-image baselines](../evidence/phase3-implementation-2026-11-30/integrated-live/legacy-baselines)
were then run under the same approved allowance: the compound input failed
extraction after two Jev calls; the false claim reached FRED and was refuted.
Original and candidate RAG images differ, and candidate development retries
were not a blinded matched evaluation. Do not generalize this small comparison.

### Why the headline still fails

The final proposal represents CPIAUCNS annual inflation, September 2024, the
inclusive May–September interval with ties, and the unchanged 3.8% assertion.
Jev selects `yes` for the questioned fields, but the selected-option scores
fall below the current **0.65 heuristic**: first-pass range-context 0.61;
second-pass range-periods 0.64, range-context 0.57 and annual-rate-periods 0.61.
The compiler therefore refuses execution. Provider `confidence` is a separate
field; neither value is a truth probability.

The repair can lower an already acceptable score on an unchanged interpretation.
The headline exhausted its eight-generation session limit. Do not reset it or
lower the threshold just to make this example green. A follow-up needs to test
the review/context contract and score policy on broader declared controls,
including invented context, wrong dates and false facts. Harel asked to keep
larger recovery research for later; this report preserves that decision.

### Concrete bugs fixed during validation

- Vertex wire schema rejected numeric enum constraints; the transport omits
  that unsupported encoding while server literal validation remains strict.
- Empty external-context references for self-contained claims were rejected.
- A returned series outside the executable catalog could abort the whole pool.
- A catalog record with null notes caused another pre-generation failure.
- Model agreement could authorize a year absent from source/context.
- Range instructions incorrectly requested every date while the schema allowed
  two boundaries. Both prompt and safe canonicalization now agree with execution.
- Clarification context was omitted from the initial retrieval query.

Each has controlled regression coverage. Failed live runs and their spending
were retained. The null-notes preflight made no generation call, but is still
shown as a failed attempt rather than quietly erased.

## Budget and evidence accounting

Approved batch B consumed **26 Jev calls, 27 generation calls, nine FRED HTTP
requests, 193,281 input tokens and 131,052 output tokens**, including its two
legacy baselines. All 11 session slots and two of six answer slots were used.
The cumulative Vertex ledger accounts for **$1.407825 of the unchanged $5 cap**,
including earlier work and uncertain reservations; this batch added $0.538713.
That ledger is a validation estimate, not the cloud bill or Jev charges.

Normal daily usage was already above the ordinary allowance before this batch.
The validation exception does not grant unrestricted website use. Saved results
can be reviewed without provider calls; new submissions may be rejected until
the normal daily allowance renews. No counters or prior reservations were reset.

The original five-case batch A remains a historical partial run with an expired
window. Its incomplete pairs are not being represented as completed evaluations.

## Local checks, review artifacts and remaining gates

- Locked API lane: **5,388 passed**; see [final log](../evidence/phase3-implementation-2026-11-30/api-tests-final.log).
- Locked frontend gate (**167 tests passed**, schemas, formatting, lint, types, unit/render tests,
  production build): [build log](../evidence/phase3-implementation-2026-11-30/web-build-final.log).
- Linux browser suite: **46 passed, four skipped**; [final log](../evidence/phase3-implementation-2026-11-30/browser-tests-final.log).
  Four provider-dependent browser cases are skipped, not passed.
- Desktop and mobile [screenshots](../evidence/phase3-implementation-2026-11-30)
  of the clarification/evidence flow are explicitly controlled browser fixtures.
  Real saved-session screenshots are labeled separately.
- Locked RAG lane with networking disabled: **113 passed, two checkpoint-dependent
  checks skipped**; [log](../evidence/phase3-implementation-2026-11-30/rag-tests-final.log).
  No reranker training or promotion is claimed.

Before Phase 3 acceptance: demonstrate the clarified headline reaching the full
interval executor through real review, demonstrate meaningful live selective
receipt reuse, and resolve or explicitly accept the review-policy limitations
against the declared negative controls. Harel must review the UI and limitations.
Phase 4 should not inherit an unaccepted foundation.

See [local startup and API details](../../../../services/api/README.md#opt-in-claim-preparation)
and the [execution checklist](MS4_EXECUTION_PLAN.md). Application defaults remain
disabled. Publishing or deploying is a separate action, not implied by this report.


## Review this local candidate

Saved real compound result: http://127.0.0.1:5177/?preparation=8aa45176698179d9314ffbda519d9989

Select **View available evidence**. The preview serves saved sessions through a
separate API on port 8004; its frontend is bound to loopback on 5177. It has no
new analysis worker or provider credentials. It is for examining the saved
results, not a fresh paid website test. The earlier app on 5175 is unchanged.
The saved sessions expire at their recorded 24-hour deadline; screenshots and
raw evidence remain available afterward.

Verified real saved-session screenshots: [desktop](../evidence/phase3-implementation-2026-11-30/live-compound-desktop.png),
[expanded evidence](../evidence/phase3-implementation-2026-11-30/live-compound-evidence.png),
[mobile](../evidence/phase3-implementation-2026-11-30/live-compound-mobile.png), and
[blocked headline](../evidence/phase3-implementation-2026-11-30/live-headline-blocked.png).
The browser review reported no page exceptions. These images display stored
real provider results; taking them did not run another model call.
