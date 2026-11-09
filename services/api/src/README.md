# Analysis API source

Import `antagonist_api`, never `src`
([D08](../../../docs/decisions/D08-python-package-naming.md)). The API uv project
uses `package = false`; Docker and the local development command expose
`services/api/src` through `PYTHONPATH`.

| Implemented location under `antagonist_api/` | Responsibility |
|---|---|
| `main.py` | Routes, deadlines/cancellation, liveness/readiness and dependency errors |
| `extraction/jev_client.py` | Backend-only bounded Jev System One requests and validated responses |
| `orchestration/argument_pipeline.py` | Parent context, Jev extraction, independent per-claim grounding/FRED verification and partial failures |
| `orchestration/argument_gate.py` | Factual prerequisites for asserted relationships; no ERE/causality verdict |
| `orchestration/ere_adapter.py` | Exact-profile mapping after passed facts; shared ERE budget, request reuse and context attachment |
| `ere_client.py` | Internal HTTP report client with bounded reads, cancellation, typed outcomes and validated identities; optional `ERE_AUTH=google-id-token` attaches a cached Cloud Run metadata-server ID token (audience = `ERE_API_URL`) within the same budget; forwards the request's `X-Request-ID` so ERE logs share its `correlation_id` |
| `retrieval.py` | RAG HTTP adapter, catalog compatibility and indexed exact-ID/phrase supplementation |
| `observations.py` | Bounded FRED requests, shared acquisition policy and observation validation |
| `verification/quantitative_verifier.py`, `verification/compositional_verifier.py` | Deterministic calculations and evidence/eligibility checks |
| `catalog.py`, `errors.py`, `logger.py` | Configuration, failures and structured logs |

The former single-result `analysis_pipeline.py` was retired; its historical test
copy is under `tests/reference/`. Production imports neither that copy nor experiments.
`routes/`, `models/`, `config.py`, `dependencies.py`, discussion and multimodal
placeholders do not establish additional capabilities. See the [API guide](../README.md)
and [argument flow](../../../docs/architecture/argument-verification-flow.md).
Shared metric mapping lives in `antagonist_contracts.ere_mapping`; the optional
report service lives in `services/ere`. Cloud release and forecasting remain
unfinished under the current team allocation.
