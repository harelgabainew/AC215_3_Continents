# Shared contracts

[Python models](src/antagonist_contracts/models.py) define the analysis boundary. Related modules define preparation, Discussion and statistical payloads. The API validates these structures, exports [JSON schemas](schemas/README.md) and supplies the data for the frontend’s generated types and runtime guards.

## Changing a contract

Update the producer, readers, saved examples and runtime validation as one change. Preserve supported older readers before enabling a new writer.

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

## Argument contract 0.10.0

`single_claim` now means one speaker's submission, with zero to six statements.
`argument` preserves verbatim spans/context and asserted links; `executions` records
every statement, including skipped/ambiguous/provider-error cases. `relationships`
records factual gates separately from independent `claim_results`. Relationship
`assessment_status` remains `not_assessed`, including when ERE context completes.

The browser keeps source spans, context, statement executions and relationship prerequisites correlated. Missing optional model context or shadow ranking may be null. Missing mandatory source or citation identities fail validation. Historical fixtures can have a different schema version. Preserve their documented compatibility rules.

## Claim sessions

[Preparation models](src/antagonist_contracts/preparation.py) cover durable requests, answers, actions, results and recovery. Revision and idempotency protect mutations. The browser can reopen an existing assessment without initiating new analysis. See [Claim behavior](../../docs/architecture/claim-preparation-flow.md).

## Discussion source preparation

The Discussion request version is independent of the nested analysis version. `discussion-2.0` supports the evidence-first path and recovery actions. Keep the legacy request reader for saved sessions. [Discussion jobs](../../docs/architecture/discussion-verification-flow.md) associate speakers, claims and citations with their original source. Structural acceptance alone cannot establish semantic correctness.

The offline demo can contain explicitly labelled `fixture` analyses. The production browser rejects them outside offline mode. Provider failures never select fixture answers.

## Standalone ERE service contract

| Profile | Responsibility |
| --- | --- |
| Frozen v1 | Validate the selected CPI/UNRATE profile and return the matching stored report. |
| On-demand v2 | Map one eligible historical predictor and target. |
| Model context v3 | Map up to three distinct predictors and one target, preserving the underlying evidence identities. |

[ERE models](src/antagonist_contracts/ere.py) and [model-context types](src/antagonist_contracts/ere_model.py) distinguish fit, unavailable and unsupported results. The [service guide](../../services/ere/README.md) describes endpoint behavior. No service response can independently establish a causal relationship or rewrite a fact.

See the [earlier compatibility notes](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/packages/contracts/README.md) for version-specific examples and historical validation records.
