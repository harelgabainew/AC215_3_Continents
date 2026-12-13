# Analysis API source

Import `antagonist_api`, never `src`
([D08](../../../docs/decisions/D08-python-package-naming.md)). The API uv project
uses `package = false`; Docker and the local development command expose
`services/api/src` through `PYTHONPATH`.

See the [API guide](../README.md) for endpoints, authorization, limits and ownership. Start in the route matching the browser's request, then follow the saved job or synchronous path.

| Implemented location under `antagonist_api/` | Responsibility |
|---|---|
| `main.py` | Routes, deadlines/cancellation, liveness/readiness, dependency errors, sign-in dependency on ready/examples/analyze and optional CORS (`CORS_ALLOWED_ORIGINS`); health and generated schema docs remain public |
| [auth.py](antagonist_api/auth.py) | Hosted Firebase identity verification and access policy. Public sign-in still requires a valid identity for protected routes. |
| [routes/preparations.py](antagonist_api/routes/preparations.py) and [routes/discussions.py](antagonist_api/routes/discussions.py) | Claim sessions, multi-speaker jobs and revision-aware actions |
| [orchestration/preparation.py](antagonist_api/orchestration/preparation.py) | Preparation and review before numerical verification |
| `extraction/jev_client.py` | Backend-only bounded Jev System One requests and validated responses |
| `orchestration/argument_pipeline.py` | Parent context, Jev extraction, independent per-claim grounding/FRED verification and partial failures |
| `orchestration/argument_gate.py` | Factual prerequisites for asserted relationships; no ERE/causality verdict |
| `orchestration/ere_adapter.py` | Exact-profile mapping after passed facts; shared ERE budget, request reuse and context attachment |
| `ere_client.py` | Internal HTTP report client with bounded reads, cancellation, typed outcomes and validated identities; optional `ERE_AUTH=google-id-token` attaches a cached Cloud Run metadata-server ID token (audience = `ERE_API_URL`) within the same budget; forwards the request's `X-Request-ID` so ERE logs share its `correlation_id` |
| `retrieval.py` | RAG HTTP adapter, catalog compatibility and indexed exact-ID/phrase supplementation; optional `RAG_AUTH=google-id-token` attaches a Cloud Run ID token (audience = `RAG_API_URL`) |
| `id_tokens.py` | Metadata-server ID-token validation and refresh rules shared by the ERE and RAG clients, plus the RAG client's thread-safe per-audience cache |
| `observations.py` | Bounded FRED requests, shared acquisition policy and observation validation |
| `verification/quantitative_verifier.py`, `verification/compositional_verifier.py` | Deterministic calculations and evidence/eligibility checks |
| `catalog.py`, `errors.py`, `logger.py` | Configuration, failures and structured logs |
| `routes/discussions.py`, `jobs/`, `discussion_worker.py` | Owner-scoped durable discussion jobs, limits, checkpoints/outbox, private task delivery and recovery |
| `discussion/engine.py`, `discussion/generation.py` | Source attribution/binding, all-source evidence, optional case/arbiter calls and validated reports |
| `orchestration/verification_context.py`, `bounded_http.py` | Shared submission context, cumulative reservations, absolute deadlines and cancellable provider transport |

The [job store](antagonist_api/jobs/README.md) persists progress. Follow the [Claim](../../../docs/architecture/claim-preparation-flow.md) or [Discussion](../../../docs/architecture/discussion-preparation-flow.md) guide to see where clarification, recovery and report generation occur. The [synchronous route](../../../docs/architecture/argument-verification-flow.md) is also available.

Keep the retired [test reference](../../../tests/reference/README.md), personal experiments and golden answers outside runtime imports.
