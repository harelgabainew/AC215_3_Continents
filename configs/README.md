# Reviewed, non-secret configuration

These files describe the current runtime. Keep secrets and machine-specific
paths out of them.

| Active file | Responsibility | Consumer |
|---|---|---|
| `fred_catalog.json` | Pinned metadata for 1,000 FRED series; no numerical histories | Shared ML catalog and RAG catalog |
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

Harel and Martin share non-cloud implementation; Pam owns cloud deployment.
The [MS3 plan](../docs/milestones/ms3/PLAN_ms3_v2.md) proposes
`argument_rules.yaml` and `ere.yaml` for bounded reasoning and ERE operation
profiles. Those files and their consumers do not exist yet. Document active
settings here when their implementation lands.
