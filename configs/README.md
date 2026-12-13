# Configuration reference

This directory contains reviewed, non-secret inputs. Use the [live environment guide](../infra/runbooks/credentials.md) for credentials and the [deployment guide](../infra/README.md) for stack settings.

| Active file | Responsibility | Consumer |
|---|---|---|
| `fred_catalog.json` | Pinned metadata for 1,000 FRED series, with a `stock_flow` label; no numerical histories | Shared ML catalog and RAG catalog |
| `catalog.yaml` | Catalog/embedding identity and reviewed metric semantics, aliases, units and calendars | `ml/src/antagonist_ml/catalog.py` and `services/rag_api/catalog.py` |
| `metric_phrases.json` | Reviewed compositional metric vocabulary; no claim IDs, dates, quantities or verdicts | `ml/src/antagonist_ml/inference/argument_context.py` and API retrieval |
| `verifier_policy.yaml` | Versioned deterministic calculation and abstention policy | `services/api/src/antagonist_api/catalog.py` and verifier |
| `chunking_policy.yaml` | Metadata document/chunk policy | `services/rag_api/chunking.py` and shared compatibility metadata |
| `ere_pilot.yaml` | Experimental seven-series ADF/BIC selection profile; its validated frozen report supplies optional application context, with scientific release approval still pending | Offline `antagonist_ml.ere.runner` snapshot/select commands; exported profile validated by the report service |
| [fred_catalog_schema.py](fred_catalog_schema.py) | Validate the shared catalog and its metadata | RAG, model export and the data-integrity checker |
| [series_identifiers.py](series_identifiers.py) | Shared series identifier handling | The explicit-ID parser in ML and the Chroma adapter |

## Catalog changes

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

Run the [data checks](../data/README.md#check-git-versioned-data) and verify compatibility with the index and reranker before releasing an updated catalog. The [index adapter](../services/rag_api/chroma_store.py) owns the embedding and collection settings.

## Runtime controls

- The API and workers use `JEV_MIN_PROBABILITY` for the shared confidence floor. Keep them aligned with `jevMinProbability` on GKE. See [routing, bounds and abstention](../docs/engineering/ms4-review-safeguards.md).
- [RAG](../services/rag_api/README.md#ranking-behavior) applies `RERANKER_MODE`. A missing or incompatible checkpoint can change ranking behavior even if retrieval is healthy.
- `ere_pilot.yaml` freezes one experimental monthly CPI and unemployment profile. The [offline pilot](../ml/README.md#offline-ere-pilot) and [Vertex bundle pipeline](../services/ere/vertexpipeline/README.md) validate its supported shape. The [ERE service](../services/ere/README.md) documents separate on-demand requests.
- [API authentication and service configuration](../services/api/README.md#authentication-and-service-configuration) and [browser configuration](../apps/web/README.md#runtime-configuration-and-sign-in) cover identity, allowed origins and provider connections.
