# Shared contracts

`antagonist_contracts` is a Python dependency, not a service. Executable definitions
are in `src/antagonist_contracts/models.py`. The API uses v0.5.0; TypeScript mirrors
it in `apps/web/src/types/analysis.ts`.

`ClaimResult.verdict_model` optionally records the separate four-class prediction
and artifact version in shadow mode. The existing deterministic `verdict` and
`eligibility` fields remain authoritative; model predictions never replace them.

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

Contract tests check schema/model agreement and all legacy fixture examples.
The recorded real response is `docs/milestones/ms2/evidence/unrate-live.json`.
It is test/demo evidence only, never an application fallback.

Future discussion, snapshot manifest and trained-model manifest designs remain
outside this first implementation.
