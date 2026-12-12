# Jev argument integration — proposed implementation sequence

**November 12 current-use note:** the later
[ERE integration](evidence/ere-stage3-2026-11-06/README.md) adds contract 0.10.0
and optional frozen statistical context. The
[November 11 cloud record](evidence/cloud-deploy-2026-11-11/README.md) documents
deployment/auth, a factual API request, logs and a succeeded ERE bundle pipeline.
Cloud MiniLM is off; independent semantic acceptance, evaluated forecasting,
generated explanation and tracked MiniLM cloud training remain open. The proposal
and November 4 evidence below retain their dates; use the
[current flow](../../architecture/argument-verification-flow.md) for runtime behavior.

**Status: implemented integration slice, November 4, 2026.** Harel requested a real FRED/calculation
handoff test before integration. The [handoff experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-fred-handoff-2026-11-04/README.md)
records that test; the [extraction/schema experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-v2-2026-11-04/README.md)
records model quality. The [implementation record](evidence/argument-integration-live-2026-11-04/README.md)
distinguishes implemented behavior, regression replays and live checks.
It supplements, rather than replaces, [PLAN_ms3_v2.md](PLAN_ms3_v2.md).

**Planning clarification from Harel, November 4:** one person's argument belongs
in the single-claim experience, even when it contains several subclaims. The
forum/discussion mode is for multiple people and remains separate. This supersedes
this document's earlier proposal to route argument extraction through discussion,
and the discussion-routing assumptions in the broader MS3 draft for this slice.
The UI and factual gate are implemented following that clarification. ERE methods
remain open. Harel subsequently requested removal of the old grounder: this
supersedes the original flag-off fallback proposal. The runtime now uses Jev;
missing credentials are an explicit dependency failure. Historical test reference
copies are outside runtime packages.

## Intended behavior

An argument request returns its original text, extracted statements and context,
asserted reasoning links, and an independent result for every statement. Eligible
historical statements use the existing exact-observation FRED client and numerical
verifier. Unresolved, negated, hypothetical, alternative and future statements
remain visible with explicit statuses and no inappropriate historical fetch.
Numerical truth of two statements does not prove the inference between them.
Links remain `not_assessed` until a separate logical/ERE assessment exists.

Keep `input_type: single_claim` for a submission from one person. Use argument
extraction within that flow; a single atomic claim remains a valid one-statement
argument. The old rule-based runtime path is removed. Do not enable the discussion route or replace its
forum demo as part of this integration. One input mode does not imply one result.

Present one parent argument, its individual factual checks, and separate reasoning
links. Check all eligible factual statements before deciding whether a relationship
is ready for ERE. A failed required factual premise undermines the argument as
stated; it does not prove that its conclusion is false. Passing the factual checks
does not establish the relationship. Section 5 defines the proposed factual gate;
section 6 describes its presentation.

The test uses saved actual Jev outputs followed by new live FRED calls. It proves
the downstream interface for those outputs; it is not a continuously running
browser-to-Jev-to-FRED endpoint, an extraction-accuracy certification, a full
historical-series ingestion job, or ERE evaluation.

## 1. Define the shared contract before wiring execution

**Change existing:** `packages/contracts/src/antagonist_contracts/models.py`,
schema exports via `scripts/export_contract_schema.py`, generated files under
`apps/web/api/generated/`, and `apps/web/api/contracts.ts`.

Propose a coordinated contract version bump (0.9.0), with backend/frontend deployed
together. Preserve native `ClaimSpec`, `VerificationCheck`, `Observation`,
`Calculation` and numerical verdict semantics.

- Add a typed argument object with original source text, stable statement IDs,
  exact Unicode code-point spans, scope, context references, directed premise
  groups, relation type/polarity, uncertainty and coverage/overflow status.
- Add an explicit per-statement execution record: resolved, needs clarification,
  skipped scope/type, provider error or numerical result. A provider error has no
  factual verdict. Allow statements with no executable `ClaimSpec` to remain visible.
- Retain `claim_results` as the numerical-result collection and map entries to
  statement IDs; add graph/execution records for every other statement. Define
  invariants: unique IDs, valid edges, exact source slices, valid context references,
  no missing statement status and no duplicate results.
- Extend `GroundingInfo.implementation` beyond its current `rule_baseline`/`fixture`
  values. Record extractor/model/prompt/compiler versions separately from reranker
  and verifier versions. Never label Jev interpretation as rule-only grounding.
- Define normal no-claim, explicit overflow and partial failure outcomes. More than
  six statements is not silently truncated. A single request may legitimately
  contain zero results, one result or several results.
- Add separate typed records for each relationship's factual gate and assessment:
  referenced statement IDs, required premise group and factual conclusion, gate
  outcome/reasons, and whether ERE is unavailable, blocked, unsupported, pending,
  failed or assessed. A gate passing is not a numerical verdict or an ERE result.
  Derive the parent summary from these records without overwriting claim verdicts.
  Unclear roles or incomplete extraction must prevent a complete-argument assessment.

The current Python response already has a result list, but frontend transport
types narrow it to a one-element tuple and runtime validation requires exactly
one item. The client also requires that result's claim text equal the entire input.
Validate the parent submitted text separately from extracted statement text and
source spans. Permit multiple statement results within `single_claim`; do not use
input mode to enforce the old one-result assumption. Merely appending backend
results will fail the current guards.

**Acceptance:** contract fixtures for zero/one/two/three/six statements, overflow,
shared context, a skipped hypothetical, one failed dependency among valid claims,
and alternatives; gate states cannot masquerade as factual verdicts, and every
relationship references existing statements. Generated schema/TypeScript and runtime guards agree. Existing
single-claim fixtures remain valid under the agreed version migration.

## 2. Promote pure extraction/compilation logic into owned modules

**Production files:**

| File | Responsibility | Experiment reference |
| --- | --- | --- |
| `ml/src/antagonist_ml/inference/argument_extraction.py` | Count/span/attribute/link request builders; structural validation; bounded graph assembly | `argument-decomposition-v2-2026-11-04/pipeline.py`, `refined` arm |
| `ml/src/antagonist_ml/inference/argument_context.py` | Model-selected source phrases and traceable context resolution | `ground_natural.py` / `ground_resolved.py` context logic |
| `ml/src/antagonist_ml/inference/jev_grounding.py` | Per-statement source/calculation questions; reviewed metric conventions | `jev-grounding-v3-2026-11-04/semantic.py` and the final natural-metric prompt |
| `ml/src/antagonist_ml/inference/grounding_compiler.py` | Compile chosen meanings into native schemas; separate static eligibility | `jev-grounding-v4-2026-11-04/layers.py` |

Shared models belong in `packages/contracts`, not a second production schema copy.
Promote and review the necessary implementation; production must never import
`experiments/` or golden reference annotations. Reuse existing period expansion,
calendar, unit/precision rules and typed constructors rather than copying verifier
arithmetic into the model adapter.

Remove experiment-only assumptions during promotion: hardcoded reference date
2026-10-18, fixed source paths, local input files, global mutable arm settings,
per-case artifact writing, benchmark labels, and test-specific fixture loading.
Capture one validated `TimeContext` per request and pass it through every stage.

Keep the tested bounds explicit: six statements, 240 source-selection tokens,
one incoming premise group per conclusion and one OR group. Represent unsupported
nested/grouped reasoning as unresolved; do not present this subset as a full ASPIC+
engine. Retain negation in the graph even when the current numerical contract
cannot execute it. Unknown populations/geographies must not inherit a broad
reviewed phrase's definition.

**Acceptance:** reproduce stored model responses offline through the promoted
builders/compiler, preserve interpretations and abstentions, test source offsets
and context provenance, and verify no benchmark imports. Then run a new independently
reviewed natural-language set; previous 70/72 schema results involved model/variant
selection and are not untouched final acceptance evidence.

## 3. Add a backend-only Jev provider adapter

**Implemented:** `services/api/src/antagonist_api/extraction/jev_client.py`.
Inject it into orchestration; pure ML modules should not own credentials or HTTP.

Use the tested System One request/response shapes and pin the model version.
Prefer a small adapter using the API's existing `httpx` dependency; alternatively
validate an SDK lock update explicitly before choosing it. Do not copy the
experiment's separate environment into production without resolving dependencies.
Validate model identity, question IDs, choices, probability structure and size
limits. Dependent questions must use actual sequential calls.

Apply bounded connect/read/overall deadlines, cancellation, concurrency, output
limits and a small explicit retry policy for retryable transport failures. Do
not retry authentication, malformed schema or insufficient-credit failures as if
they were transient. Record stage latency, tokens, versions and error categories
without keys, raw sensitive input or credential-bearing URLs.

**Acceptance:** mocked timeout/429/auth/malformed-response tests, secret-safe logs,
bounded concurrent requests and a live smoke. If Jev is
unavailable, return an explicit extraction dependency error; never silently process
a multi-claim submission as one claim or label a fallback as Jev extraction.

## 4. Preserve retrieval and the tested metric conventions

**Change existing:** `services/api/src/antagonist_api/retrieval.py`.
Use current RAG/active reranking and its provenance checks. It already supplements
some compositional metric mentions; inspect and extend that path instead of
creating another metadata catalog inside the API.

For each statement, search using its resolved text. Retrieve missing source-explicit
IDs and reviewed metric alternatives by real indexed lookup, preserving metadata
and catalog fingerprints. Use longest specific phrase matches; “Core PCE inflation”
must not accumulate generic CPI alternatives. Supply the same reviewed conventions
to Jev, with qualifiers intact. Record supplemental retrieval separately from
reranking; fetching ten candidates does not mean the current reranker scored ten.

**Acceptance:** single claim comparing two series, IDs inherited from another
clause, headline/core/PCE inflation, subgroup/geography rejection, and complete
alternative definitions. No expected series from the golden labels may enter requests.

## 5. Orchestrate per-statement fetching and calculation

**Implemented:** `services/api/src/antagonist_api/orchestration/argument_pipeline.py`.
**Change existing:** `services/api/src/antagonist_api/main.py`; use the new pipeline
for `single_claim` requests. The old `analysis_pipeline.py` is removed from runtime;
the deterministic observation/verifier modules are reused.

For each statement: enforce scope → resolve context → retrieve metadata → populate
native schema → validate static eligibility → call existing `claim_problem` →
call existing `ObservationClient.observations` → call existing
`QuantitativeVerifier.verify`. Preserve every stage's result and reason.

Reuse `observations.py`, `verification/quantitative_verifier.py`,
`verification/compositional_verifier.py` and
`ml/src/antagonist_ml/inference/check_periods.py`. The handoff test intentionally
uses these real modules, rather than reimplementing their runtime arithmetic.

- Fetch only required observations. An inflation-rate comparison may need both
  endpoint months and their year-earlier CPI observations for each reviewed series.
- Keep missing observations, incompatible calendars, contradictory alternative
  readings and provider failures separate. No nearest-date substitution, cached
  fixture fallback, guessed numbers or unsupported frequency conversion.
- A false factual claim is a successful calculation yielding `REFUTED`, not a
  pipeline failure. `INSUFFICIENT_EVIDENCE` can also be the correct safe result.
- Limit argument-wide observation requests and provider concurrency. If sharing
  identical reads, preserve the actual fetch time and provider realtime interval.
  The experimental HTTP cache is instrumentation, not a production cache design.
- Specify one argument-wide acquisition/vintage policy before aggregating evidence.
  Current production pinning is within a claim. Reusing histories across claims
  requires explicit cross-claim provenance; do not silently mix revisions.
- Return successful statement results when a different statement fails, using the
  new typed partial-error contract. If the whole required provider path is unavailable,
  return a dependency failure. Never turn operational failure into `REFUTED`.

### Factual gate before relationship assessment

**Implemented:** `services/api/src/antagonist_api/orchestration/argument_gate.py`.
Keep this deterministic decision separate from Jev extraction and ERE statistics.
Evaluate it after collecting individual results; do not stop checking the other
claims when one is refuted. Evaluate each link using its own required statements,
so a failed unrelated claim cannot block every relationship in the submission.

For the first supported structure, a positive relationship between historical
factual claims with an `all_of` premise group, use these outcomes:

| Required factual results | Gate / proposed visible message | ERE action |
| --- | --- | --- |
| A required premise or asserted factual conclusion is refuted | Factual checks failed: argument not supported as stated; identify exactly which claim failed | Skip this relationship and explain why |
| No required claim is refuted, but at least one lacks sufficient evidence, is ambiguous or has a provider error | Cannot yet assess the argument; preserve the individual reason | Do not run this relationship assessment |
| All required factual claims are supported and structure/roles are resolved | Factual claims supported; relationship not yet established | Check ERE task/model eligibility |

Preserve the conclusion's independent verdict when a premise fails. Do not apply
“any false statement refutes everything” to independent claims, `any_of` premises,
conditionals, hypothetical statements or negated relationships. Keep these
structures visible with an explicit unsupported/unresolved gate until their
assessment rules are defined and tested. A lone factual claim needs no relationship
gate. Partial extraction cannot be summarized as a fully assessed argument.

Passing the gate only makes a relationship eligible for further consideration.
Until ERE is implemented, record `not_assessed` with an explicit unavailable-stage
reason. Later, a separate eligibility check must match the question, series,
frequency, history and time window to an evaluated ERE capability. Do not reuse
the few endpoint observations from factual verification as a sufficient modeling
history. ERE acquisition/preparation and model evaluation remain separate work.

ERE method selection is still open: association, incremental predictive information
and forecasting answer different questions. Its result must identify the actual
task, method, data/time window, uncertainty, limitations and model/report provenance.
Correlation or better prediction alone cannot establish a causal assertion; an
ERE error or unsupported task cannot refute a factual claim. No rule in this slice
turns `SUPPORTED + SUPPORTED` into “valid argument.”

**Acceptance:** the saved actual Jev schemas pass the live handoff and exact
recorded-response replay; independent arithmetic agrees on decided readings.
Test mixed supported/refuted/insufficient results, missing/null evidence, incompatible
vintages, provider errors, no-claim/overflow and forbidden fetches. Add amount-of-change
and annual-mean acceptance cases separately: the present eligible cohort covers
compare, value and cross checks, not every existing numerical operation.
Add gate fixtures for a false premise with a true conclusion, a false conclusion,
all-supported facts without ERE, an ambiguous required claim, provider failure,
independent claims, OR/conditional relationships and incomplete extraction. Verify
that other claims still finish and unsupported structures never receive invented
argument-level verdicts.

## 6. Present one person's argument and its subclaims

**Change existing:** `apps/web/api/client.ts`, `apps/web/api/contracts.ts`,
`apps/web/features/workspace/Workspace.tsx`,
`apps/web/features/workspace/LiveWorkspace.tsx`,
`apps/web/features/claims/LiveClaimsScreen.tsx`,
`apps/web/features/evidence/LiveClaimReview.tsx`,
`apps/web/features/evidence/LiveEvidenceMap.tsx` and
`apps/web/features/review/model.ts`, plus their workspace state owners. Reuse
`apps/web/features/claims/LiveVerdict.tsx` for individual factual verdicts.

Keep the single-claim entry point and submit `input_type: single_claim`. Proposed
helper text can explain that one person's argument may contain several factual
claims. Do not change the discussion/forum or screenshot experience in this slice.

- **Parent argument:** retain the full original text and one submission identity.
  Nest subclaims beneath it; do not turn extracted claims into separate speakers
  or forum posts. Show the factual-gate summary separately from claim verdicts.
- **Claims screen:** show stable C1/C2/etc. IDs, source wording and necessary
  inherited context, each with its independent verdict or unresolved/error reason
  and a View evidence action. Replace the hardcoded one-claim count. Preserve a
  simple layout when only one claim exists; do not invent a second claim or link.
- **Evidence panel:** select a statement by ID, rather than always reading
  `claim_results[0]`. Show that claim's interpretation, periods, selected series
  and alternatives, observations, units, calculation and provenance. Keep its
  source text and parent context visible. Switching selection must never show
  another claim's evidence under the selected heading.
- **Relationship assessment:** show the linked IDs and the user's asserted
  wording (for example, C1 → C2, “therefore”). Separately display the factual gate
  and why ERE was skipped, is unavailable or cannot support the requested task.
  Later show actual ERE evidence and limitations here, without mixing statistical
  assessment with the deterministic calculation panel or implying causality.
- **Evidence map:** group claims under the parent argument; distinguish source
  evidence from asserted reasoning links and their assessment status. An asserted
  arrow must not visually imply that the system has verified the relationship.

Example: a refuted inflation premise and supported unemployment conclusion retain
both verdicts. The parent reads “Argument not supported as stated”; the link reads
“Not assessed: a required factual premise failed.” If both claims are supported
but ERE is not built, show “Factual claims supported; relationship not assessed.”
These are proposed labels, not an implemented aggregate truth score.

Retain cancellation, timeouts, accessible loading/error states and keyboard/focus
handling for evidence selection. Editing the parent invalidates its extracted
claims, evidence, gates and relationship results before rerunning; never keep stale
results attached to revised text. Successful claims remain inspectable when others
fail. Test one-, two- and three-claim layouts, selection/evidence correspondence,
partial failures and historical receipt compatibility. Then test browser → Nginx → actual
API → mocked external dependencies and separately record a small live example.

## 7. Delivery order, ownership and release evidence

Harel and Martin share extraction, contracts, backend, UI and tests. Pam owns
cloud configuration, secrets, deployment, monitoring and rollback. This follows
the [existing allocation](../../team/README.md); it does not assign an unrecorded
individual lead or invent teammate approval.

Implement in small reviewable slices: shared contract and fixtures → pure adapters
and provider client → backend argument pipeline with UI disabled → API integration
tests → live UI → staged deployment. Ship API/frontend contract changes together.
Rollback requires reverting the coordinated API/frontend release. The old grounder
is not a runtime fallback. Preserve provenance for previously completed results.

For Pam: provision backend `JEV_API_KEY` alongside the existing FRED secret, confirm
outbound provider access, set quotas/timeouts/concurrency, and monitor argument-level
latency, costs, extraction failures, per-claim abstentions and provider failures.
No secret belongs in browser build variables or committed files. A hosted extraction
API is not evidence of completed ERE training or the course's other ML obligations.

Update the API/contract/frontend READMEs, architecture/flow guide, test guide,
runbooks and current capability statements only as their slices land. Keep golden
datasets frozen and inventory new evidence. CI stays offline by default: recorded
HTTP/Jev fixtures for reproducibility, with a separately opted-in credentialed smoke.

Before enabling the path for the team, retain: passing contract and single-claim
regressions; independently reviewed extraction/grounding cases; recorded offline
handoff; real FRED evidence with timestamps; one live browser argument; per-claim
failure/isolation tests; and a coordinated release rollback procedure. The original 15/19 reserved
complete argument-to-schema result remains a known quality limitation, not a
production-acceptance claim.

The bounded extraction accuracy limitations remain. ERE implementation, a fresh
independent acceptance dataset and cloud deployment are not completed by this slice.
