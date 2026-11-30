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
permit summing values across periods. On-demand ERE uses the labels to aggregate
faster inputs to the model calendar: the last stock observation and the sum of
flow observations in each period.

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

ERE has no YAML profile. Its five controls and ADF/BIC settings are code defaults
in [live.py](../ml/src/antagonist_ml/ere/live.py) and
[selection.py](../ml/src/antagonist_ml/ere/selection.py). The API enables
attachment with `ERE_API_URL`; the claim-to-series mapping is in shared contracts,
not a YAML rule inferred from the user's words. The former offline
`ere_pilot.yaml` profile was removed with the frozen-report service on
November 30, 2026.

Firebase authentication (`AUTH_MODE=firebase`), CORS, private-service identity
tokens (`RAG_AUTH`/`ERE_AUTH`) and frontend `/app-config.json` are environment/
deployment inputs, not settings consumed from these YAML scaffolds. See the
[API configuration](../services/api/README.md#authentication-and-service-configuration)
and [web runtime configuration](../apps/web/README.md#runtime-configuration-and-sign-in).
