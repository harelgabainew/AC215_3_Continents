# Shared contracts

**Offline review mode:** Discussion source records accept current-schema analyses
labelled `fixture` as well as `live`, retaining all source/reference invariants.
This changes a Python validator, not the exported analysis mode enum or schema
version. The frontend accepts fixtures only in an explicit offline session;
production providers never load demo fixtures.

**Phase 6 additive contract:** `ere_model.py` defines `ere-service-3.0` and
`ere-model-fit-1`; `ere_model_mapping.py` maps independently verified source-owned
checks to at most three distinct predictors. The outer AnalysisResponse remains
0.10.0 with a mutually exclusive optional `ere_model` attachment. V1/v2 readers
remain. Numerical invariants, source/link references and report hash/summary
consistency are validated; generated schemas/types and frontend runtime guards
must ship with the API. See the [integration report](../../docs/milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md).

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../../docs/milestones/ms4/documents/STATUS_MS4.md). Published application `56a0c2d`
passed all GitHub Tests jobs; cloud deployment and independent model acceptance
remain separate. The detailed component commands below remain authoritative.

`antagonist_contracts` is a Python dependency, not a service. Executable definitions
are in `src/antagonist_contracts/models.py`, `argument.py` and `ere.py`.
The live analysis API uses v0.10.0. Frontend transport
types in `apps/web/api/generated/` are generated from the exported JSON schemas;
`apps/web/api/contracts.ts` narrows those types and validates incoming fields and
evidence references at runtime.

Requests accept a validated optional `reference_date` and IANA `time_zone` (default UTC). Responses preserve `time_context`; claims include `resolved_periods` and an optional `temporal_issue`. These fields explain relative dates and ambiguous intervals without asserting historical data vintages. See the [grounding time guide](../../docs/milestones/ms2/grounding-time-context.md).

v0.7.0 removed `ClaimResult.verdict_model` and the `trained_model` grounding
implementation. v0.8.0 adds nullable `ClaimSpec.verification_check`: typed metric
alternatives, periods, transformation, comparison/threshold/change, quantity,
unit scale and direction. Legacy interpretations leave it null. All alternatives
must agree before a factual verdict; calculations cite the entire validated
evidence set and explain each reading. The numeric calculation result displays
the first reading. Deploy API and frontend together; the frontend expects v0.10.0.
The deterministic `verdict` and `eligibility` remain authoritative.

`SeriesCandidate.reranking` optionally records status (`applied`, `skipped`,
`unavailable`, `busy`, `failed`), model/policy versions, finite relevance logit,
and original/returned ranks. Non-applied results preserve position and have no
score. `SeriesCandidate.score` still contains the original retrieval distance or
rule marker. The envelope's `model_version` identifies a reranker applied to
the candidate list, or null; `grounding.version` identifies the typed compiler, with separate Jev model and prompt versions.

Decimal values are strings. Missing observations are null. Amount claims have
an explicit claimed_quantity_unit.
`transformation` distinguishes absolute from relative percentage change;
`comparison_basis` identifies a monthly year-over-year comparison. Annual means
are explicit in `aggregation` and link all 24 source observations. Live responses carry
FRED realtime dates and acquisition timestamps, catalog/parser/verifier versions,
and the retrieved series and embedding revision. Snapshot fields are nullable
for compatibility with the explicitly synthetic v0.1 examples; live responses
never claim to use an observation snapshot.

Regenerate schemas after changing models:

```powershell
uv run --project services/api --locked python scripts/export_contract_schema.py
```

Then regenerate and check the frontend consumer:

```powershell
Push-Location apps/web
npm run contracts:generate
npm run check
Pop-Location
```

Commit the models, schema exports and generated TypeScript together. The generator
records a schema hash so constraints that TypeScript cannot express still trigger
drift failures. Do not edit generated files manually. Run the backend contract
tests as well: `uv run --project services/api --locked python -m pytest -q tests/contracts`.

Contract tests check schema/model agreement and all legacy fixture examples.
The recorded real response is `docs/milestones/ms2/evidence/unrate-live.json`.
It is test/demo evidence only, never an application fallback.

Discussion Live has an independent `discussion-1.0` schema family in
`src/antagonist_contracts/discussion.py`, re-exported through the shared model
authority and package. It preserves the one-person 0.10.0 contract and embeds
validated live source analyses without flattening their identifiers. Its feature
gates default off; local implementation and offline tests do not establish cloud
availability or independent model acceptance. The internal ERE service has its own versioned interface;
its request/response envelopes can now be attached to an assessed factual gate.

Discussion exports are `discussion_request.json`, `discussion_job.json` and
`discussion_capabilities.json`. The same schema command above exports all of them.
Source IDs, reply order, exact Unicode code-point spans, bound statement ownership,
complete original-source retention, citation ownership and generation revision
consistency are validated. A job reports its immutable input hash and monotonic
revision; private owner UID and internal attempt records are not public response
fields. Provider credentials are never stored in job documents. `completed` requires all three accepted role
records; their `semantic_status` remains `not_evaluated`, because structural
validation is not independent semantic acceptance. See the
[durable job boundary](../../services/api/src/antagonist_api/jobs/README.md).

The additive `preparation-1.0` and `claim-preparation-session-1` contracts live in `src/antagonist_contracts/preparation.py`. Export request, result, answer, action, capabilities and session schemas/types together. Session validators bind receipts to current ready predicates and relationship gates to their current facts. Independent `argument-1.1` supports overlapping spans for distinct prepared predicates; legacy `argument-1.0` remains strict. `VerificationCheck` adds `range_high`, `range_low` and explicit `range_ties`. See [Claim preparation](../../docs/architecture/claim-preparation-flow.md); default-off implementation is not live acceptance.

## Argument contract 0.10.0

`single_claim` now means one speaker's submission, with zero to six statements.
`argument` preserves verbatim spans/context and asserted links; `executions` records
every statement, including skipped/ambiguous/provider-error cases. `relationships`
records factual gates separately from independent `claim_results`. Relationship
`assessment_status` remains `not_assessed`, including when ERE context completes.
Jev grounding records model, prompt and compiler versions. Python
and browser validators reject dangling IDs, mismatched spans and invented passing
gates. Deploy the generated types, frontend guards and API together. Python still
reads historical 0.9.0 fixtures; this does not authorize mixing a current API with
an older browser build.

Each relationship has `ere_status` (`completed`, `unsupported`, `unavailable`,
`error` or `blocked`) and nullable `ere_code`, `ere_message`, `ere_request` and
`ere_response`. A local mapping refusal needs no fabricated service exchange.
When envelopes are present, both are required, their status/code/message must
match the assessment, and their IDs/profile must agree. Completed and error
states require envelopes; historical unavailable/blocked/unsupported records can
omit them. Only a passed factual gate may carry an ERE exchange.

`ere_mapping.py` is the shared pure mapping authority for the backend and contract
validator. The current profile accepts one asserted premise and one conclusion:
an explicit `CPIAUCSL` percentage change between adjacent months, followed by a
`UNRATE` level comparison between two ordered months. Both checks must use one
series, level inputs, scale one and no right-hand metric,
magnitude conversion or daily qualifier. Alternative series are ambiguous; ordinary
year-over-year inflation and multi-month CPI changes do not match this profile.
Rise/decline predicate direction does not change the signed metric; either is
eligible, without implying that ERE assesses the direction of the relationship.
The request window spans all months used by the two checks. Attached requests
must equal this mapping of the actual factual claims, not a reinterpretation of
their prose. Completed reports must match both metrics and contain the whole claim
window in their fitted sample. The diagnostic remains about that full sample;
there is no new fit for the requested subperiod.

### On-demand historical context

When `ERE_ON_DEMAND=true`, a passed factual gate can carry `ere_live` instead of
the legacy `ere_request`/`ere_response` pair. The request binds the premise and
conclusion to their grounded native FRED IDs. The response contains a validated
projection of the fresh fit (sample, frequency, vintage, lags, transforms, and
retention) or a refusal/error. The fitted sample does not have to contain the
dates checked for the factual statements. `assessment_status` stays
`not_assessed`, and historical evidence cannot coexist with a v1 exchange.

## Standalone ERE service contract

`ere.py` defines `ERERequest` and `EREResponse` under `ere-service-1.0`. They are
exported as `schemas/ere_request.json` and
`schemas/ere_response.json` by the same `scripts/export_contract_schema.py`
command. The same types are embedded in `AnalysisResponse` 0.10.0 relationship
records and generated frontend types. The browser validates them before rendering
the separate statistical-context panel; it does not call the ERE service directly.

Requests bind analysis/link/statement IDs, profile, target and predictor metrics,
and an inclusive month-start claim window. Metric identities distinguish levels,
monthly percentage changes and year-over-year transformations. Responses echo
the correlation fields and carry either a completed diagnostic result or an
explicit unsupported/unavailable/error state. A completed result includes frozen
run/snapshot/report identities, the full fitted sample, lag selection and BIC
removal history, retained predictors and limits. Numeric estimates are finite
decimal strings; they are not observed numerical facts.

The validators enforce sample/ID consistency, complete removal history,
monotonically improving accepted BIC removals and status/payload agreement.
`context_only: true`, `evaluation_mode: in_sample`,
`causal_status: not_established`, `direction_status: not_assessed` and
`uncertainty_status: not_evaluated` cannot be promoted to a causal or factual
verdict. The application establishes the factual gate before calling the service;
the standalone service cannot infer that gate from caller-supplied correlation IDs.

See the [ERE service commands and endpoints](../../services/ere/README.md),
[stage 3 evidence](../../docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
and the [integration plan](../../docs/milestones/ms3/ERE_INTEGRATION_PLAN.md).

## Discussion source preparation (local Phase 4)

`DiscussionSourcePreparation` is exported through the shared models and package
alongside `schemas/discussion_source_preparation.json`. Its generated frontend
type, runtime schema and `api/discussion-preparation.ts` guard are updated together.
Legacy v1 jobs retain their main-post invariants. Version 2 jobs add waiting, source preparations and focus/actions. `AnalysisResponse.argument` also accepts the prepared `argument-1.1` graph; `argument-1.0` remains strict.

The record binds the existing 32-character job ID and 64-character input content
hash to an exact `DiscussionSource` and `PreparationResult`. The nested result ID
includes that scope; its numbered revision tracks source clarification separately.
Author/reply metadata is retained, source ID/text must match exactly, and nested
preparation validators enforce context/provenance ownership. Predicate C1 in one
source cannot share a global identity with C1 in another source, job or input.

The v2 parent workflow persists these preparations and exposes the typed `discussion_preparation_action.json` contract at the owner-scoped job action endpoint. Readiness is not a factual result. Both preparation ownership and classified assertion binding must permit execution. Export the job/request/action schemas and generated types/runtime guards together. See the [current flow](../../docs/architecture/discussion-preparation-flow.md).
