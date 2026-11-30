# Shared contracts

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../../docs/milestones/ms4/STATUS_MS4.md). Published application `56a0c2d`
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
availability or independent model acceptance. An on-demand ERE request and
response can be attached to an assessed factual gate as `ere_live`.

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
`error` or `blocked`), nullable `ere_code` and `ere_message`, and an optional
`ere_live` record. A local mapping refusal needs no fabricated service exchange.
Completed and error states require `ere_live`; unavailable, blocked and
unsupported records can omit it. Only a passed factual gate may carry one, and its
status, code and message must match the assessment.

`ere.py` defines the record: `EREHistoricalRequest` binds the analysis, link and
statement IDs to the premise's and conclusion's grounded native FRED IDs
(`predictors` and `target`). `EREHistoricalResponse` carries the fit summary or a
refusal/error: per explanatory series `relevant`, `direction` and
`long_run_effect`; the final `equation`; the `sample`; and `data_vintage` (see the
[ERE service](../../services/ere/README.md#what-a-request-does)). The record is
closed: any other field is rejected. Validators require a direction to follow the
sign of a relevant series' long-run effect, relevance to match presence in the
equation, and the equation to start with the target's own lags.

`ere_mapping.py` is the shared pure mapping authority for the backend and contract
validator. It accepts jointly asserted (`all_of`) premises and one non-predictive
conclusion, each checked against one series with no right-hand metric. Premise
series become `predictors` in premise order, each once (at most three); the
conclusion series is the `target` and no premise may share it. Alternative series
are ambiguous. Transforms and claim dates do not change the
mapping: the fitted sample does not have to contain the checked dates, and
`assessment_status` stays `not_assessed`. Attached requests must equal this mapping
of the actual factual claims. The frozen-report envelopes (`ere_request`,
`ere_response`, `ere-service-1.0`) were removed on November 30, 2026; a stored
record that still contains them no longer validates. See the
[ERE service](../../services/ere/README.md).
