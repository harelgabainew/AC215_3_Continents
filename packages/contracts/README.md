# Shared contracts

`antagonist_contracts` is a Python dependency, not a service. Executable definitions
are in `src/antagonist_contracts/models.py` and `argument.py`. The API uses v0.9.0. Frontend transport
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
the first reading. Deploy API and frontend together; the frontend expects v0.9.0.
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

Future multi-speaker discussion and ERE artifact/report designs remain separate
from the implemented one-person argument contract.

## Argument contract 0.9.0

`single_claim` now means one speaker's submission, with zero to six statements.
`argument` preserves verbatim spans/context and asserted links; `executions` records
every statement, including skipped/ambiguous/provider-error cases. `relationships`
records factual gates separately from independent `claim_results`. ERE remains
`not_assessed`. Jev grounding records model, prompt and compiler versions. Python
and browser validators reject dangling IDs, mismatched spans and invented passing
gates. Deploy the generated types, frontend guards and API together.
