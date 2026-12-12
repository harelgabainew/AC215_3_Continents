# Analysis API source

Import `antagonist_api`, never `src`
([D08](../../../docs/decisions/D08-python-package-naming.md)). The API uv project
uses `package = false`; Docker and the local development command expose
`services/api/src` through `PYTHONPATH`.

| Implemented location under `antagonist_api/` | Responsibility |
|---|---|
| `main.py` | Routes, deadlines/cancellation, liveness/readiness, dependency errors, sign-in dependency on ready/examples/analyze and optional CORS (`CORS_ALLOWED_ORIGINS`); health and generated schema docs remain public |
| `auth.py` | Optional `AUTH_MODE=firebase`: verifies the Firebase ID token (RS256 against Google's cached public keys; issuer/audience `FIREBASE_PROJECT_ID`; expiry) and admits verified Google accounts under `AUTH_ACCESS_POLICY=public`, or requires `AUTH_ALLOWED_EMAILS` membership under the default `allowlist` policy; 401/403/503 with no token text in logs. Unset in Compose and tests |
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

The former single-result `analysis_pipeline.py` was retired; its historical test
copy is under `tests/reference/`. Production imports neither that copy nor experiments.
Remaining empty models/config/dependencies and multimodal placeholders do not
establish additional capabilities. Discussion is implemented through the specific
modules above; see the [API guide](../README.md),
[argument flow](../../../docs/architecture/argument-verification-flow.md) and
[Discussion Live flow](../../../docs/architecture/discussion-verification-flow.md).
Shared metric mapping lives in `antagonist_contracts.ere_mapping`; the optional
report service lives in `services/ere`. The
[November 11 cloud record](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
documents API/RAG/ERE deployment, an authenticated factual result and an API/RAG
log trace, with RAG reranking off. Held-out ERE evaluation, forecasting and
trained-reranker cloud serving are not established by that record.
