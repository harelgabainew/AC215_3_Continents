# Reviewed, non-secret configuration

These files describe current runtime and explicit offline workflows. Keep secrets and machine-specific
paths out of them.

| Active file | Responsibility | Consumer |
|---|---|---|
| `fred_catalog.json` | Pinned metadata for 1,000 FRED series, with a `stock_flow` label; no numerical histories | Shared ML catalog and RAG catalog |
| `catalog.yaml` | Catalog/embedding identity and reviewed metric semantics, aliases, units and calendars | `ml/src/antagonist_ml/catalog.py` and `services/rag_api/catalog.py` |
| `metric_phrases.json` | Reviewed compositional metric vocabulary; no claim IDs, dates, quantities or verdicts | `ml/src/antagonist_ml/inference/argument_context.py` and API retrieval |
| `verifier_policy.yaml` | Versioned deterministic calculation and abstention policy | `services/api/src/antagonist_api/catalog.py` and verifier |
| `chunking_policy.yaml` | Metadata document/chunk policy | `services/rag_api/chunking.py` and shared compatibility metadata |
| `ere_pilot.yaml` | Experimental seven-series ADF/BIC selection profile; its validated frozen report supplies optional application context, with scientific release approval still pending | Offline `antagonist_ml.ere.runner` snapshot/select commands; exported profile validated by the report service |

`grounding_model.yaml`, `retrieval.yaml` and `limits.yaml` are unused comment-only
scaffolds. They do not select a trained grounder or configure current retrieval
or resource limits. Embedding/index constants live in
`services/rag_api/chroma_store.py`; executable contracts and individual clients
currently define their own bounds. Runtime environment inputs are documented in
[credentials and configuration](../infra/runbooks/credentials.md).

`stock_flow` labels are project metadata for ERE. `flow` means activity
measured over a period, such as sales, output, receipts, or transactions.
`stock` includes balances and population levels, as well as stock-like measures
such as prices, inflation, and other non-additive rates. An annualized GDP level
or production volume index still describes a flow; the label alone does not
permit summing values across periods. The frozen ERE pilot does not use these
labels to change its model.

The [catalog refresh script](../scripts/refresh_fred_catalog.py) retains labels
for unchanged definitions. For new or redefined series, pass `--labels PATH`
with a JSON object mapping each affected FRED ID to `"stock"` or `"flow"`. The
script lists missing IDs and leaves the existing catalog unchanged until all
labels are valid.

Harel and Martin share non-cloud implementation; Pam owns cloud deployment.
The [MS3 plan](../docs/milestones/ms3/PLAN_ms3_v2.md) proposes
`argument_rules.yaml` and `ere.yaml` for bounded reasoning and ERE operation
profiles. Those files and their consumers do not exist yet. Document active
settings here when their implementation lands.

`ere_pilot.yaml` is a separate, executable **offline** profile, not the planned
general ERE operation registry. The runner validates its exact supported shape:
UNRATE target, CPI predictor, five fixed controls, monthly 2000–September 2025
history and explicit ADF/BIC settings. Editing it does not enable new application
coverage; unsupported profiles are rejected. See the [ML commands](../ml/README.md#offline-ere-pilot),
[integration plan](../docs/milestones/ms3/ERE_INTEGRATION_PLAN.md) and
[stage 1 evidence](../docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md).
The API enables attachment with `ERE_API_URL`; the exact supported claim mapping
is in shared contracts, not a new YAML rule inferred from the user's words.
See [application evidence](../docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md).

The [Vertex AI bundle pipeline](../services/ere/vertexpipeline/README.md) also
uses the fixed pilot profile for explicit snapshot/select/validate steps;
validated bundles require separate promotion to serving. The
[November 11 cloud record](../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
documents that path, not broader metric support or forecasting validation.
Firebase authentication (`AUTH_MODE=firebase`), CORS, private-service identity
tokens (`RAG_AUTH`/`ERE_AUTH`) and frontend `/app-config.json` are environment/
deployment inputs, not settings consumed from these YAML scaffolds. See the
[API configuration](../services/api/README.md#authentication-and-service-configuration)
and [web runtime configuration](../apps/web/README.md#runtime-configuration-and-sign-in).
