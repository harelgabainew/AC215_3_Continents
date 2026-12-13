# API and workers

FastAPI authenticates callers, admits work, records evidence and serves saved results. The hosted API and worker run as separate GKE deployments built from the same image. The worker performs provider calls and records progress outside the browser request.

[Startup](../../infra/runbooks/startup.md) · [Verification](../../docs/architecture/argument-verification-flow.md) · [Worker state and budgets](src/antagonist_api/jobs/README.md) · [Contracts](../../packages/contracts/README.md)

## Run and verify

From the repository root, run `just up` for the credential-free examples or `just up-live` after configuring real providers. `just test-api` runs the locked API suite. Use `just status` or `just status live` to inspect containers and `just logs live` for the live profile.

| Route under `/api/v1` | What the client receives |
| --- | --- |
| `GET /health` | Lightweight process health. This is the public probe. |
| `GET /ready` | An authenticated check in hosted mode. The live path can use provider quota. |
| `GET /examples` | Catalog version and example inputs |
| `POST /analyze` | Synchronous analysis of one person's argument. This route creates no durable history ID. |
| `GET /preparations/capabilities` and `GET /discussions/capabilities` | Features the connected backend supports |
| `POST /preparations` and `POST /discussions` | Accepted session or job, status 202. Poll its ID to see progress. |
| `GET /preparations/{sid}` and `GET /discussions/{job_id}` | The owner's saved state, available facts and limitations |

## Opt-in Claim preparation

The [Claim router](src/antagonist_api/routes/preparations.py) exposes actions under `/api/v1/preparations/{sid}`. New recovery-capable clients send `evidence_first: true`. The executor runs verification first, preserving completed checks before asking for clarification.

- `recover` requests one round on unresolved checks. `assessment` requests the cited summary for the current evidence.
- `answers` and `execute` support the preparation-first workflow. `retry` and `cancel` follow the stored transition rules.
- Send the required `Idempotency-Key` and the current `expected_revision` for versioned mutations. Reopening a saved result does not grant a new recovery round.

See [session semantics](../../docs/architecture/claim-preparation-flow.md) for recovery, cancellation and saved links.

## Discussion execution

The [Discussion router](src/antagonist_api/routes/discussions.py) accepts attributed sources. `POST /api/v1/discussions/{job_id}/preparation` handles versioned review actions. `POST /api/v1/discussions/{job_id}/cancel` requests cancellation. An accepted job can still finish with missing coverage or an incomplete report.

Each source receives a classification and eligible independent factual checks. The worker assembles the registry before generating Support, Oppose and Arbiter outputs. It preserves completed evidence if a role fails. See the [stage sequence](../../docs/architecture/discussion-verification-flow.md) and [recovery contract](../../docs/architecture/discussion-preparation-flow.md).

## Authentication and service configuration

Hosted startup requires Firebase authentication. The public access policy admits verified Google accounts and still checks job ownership. Configure browser origins separately. Local development may omit authentication only in an appropriate local profile.

| Environment input | Implemented behavior |
|---|---|
| `AUTH_MODE` | Blank disables user authentication; `firebase` enables Firebase ID-token checks. `AUTH_ENABLED` is not read. |
| `FIREBASE_PROJECT_ID` | Required with Firebase mode; fixes the accepted token audience and issuer. RS256 signatures use Google's cached public keys. |
| `AUTH_ACCESS_POLICY` | `allowlist` (default) or `public`; public admits every verified Google account, still requiring a valid Firebase token. |
| `AUTH_ALLOWED_EMAILS` | Comma-separated, case-insensitive email list, used only under `allowlist`; an empty list admits nobody under that policy. |
| `CORS_ALLOWED_ORIGINS` | Comma-separated browser origins for direct API access; permits GET/POST and authorization/content/request-ID headers, and exposes `X-Request-ID`. Not needed for the same-origin Compose proxy. |
| `RAG_API_URL`, `RAG_AUTH` | Metadata-service origin; `RAG_AUTH=google-id-token` obtains a cached metadata-server ID token with that HTTPS origin as audience. |
| `ERE_API_URL`, `ERE_AUTH` | Optional report-service origin; `ERE_AUTH=google-id-token` uses a separate cached metadata-server ID token for that HTTPS origin. Blank URL disables report attachment. |

The browser token identifies a user. Internal Cloud Tasks and Scheduler calls use service identity. Cloud Run uses IAM for protected service calls. GKE supplies the in-cluster RAG and ERE endpoints through [application Pulumi](../../infra/gke-apps/pulumi/index.js). The application does not forward the user's ID token to those services.

### Admission and reliability

The configured per-account and IP limits use durable counters. Daily admission and cumulative provider budgets are additional controls. HTTP 429 responses carry a retry hint. Check the reason code before retrying. A credential or store failure can return 503. See [safeguards](../../docs/engineering/ms4-review-safeguards.md) and [monitoring](../../infra/runbooks/gke-alerts.md).

The worker authenticates `/internal/discussions/run`, `/internal/preparations/run` and `/internal/discussions/reconcile`. A near-expiry workload token triggers one metadata retry after half a second. The 60-second margin still applies. This retry happens before a database or queue request.

## Provider profiles

| Setting | Effect |
| --- | --- |
| `JEV_MIN_PROBABILITY` | Selected-choice floor for eligible routing decisions. The default is 0.65. |
| `CLAIM_PREPARATION_ENABLED` and `DISCUSSION_PREPARATION_ENABLED` | Enable durable preparation workflows. The live Compose and hosted profiles enable both. |
| `CLAIM_ASSESSMENT_ENABLED` and `PHASE5_REPORTS_ENABLED` | Enable the Claim assessment and expanded Discussion reports. |
| `ERE_MODEL_CONTEXT` | Select v3 context for eligible historical relationships. A missing model fit preserves completed facts. |

Configure the API and worker together. A mismatched fingerprint prevents a stale job from publishing under a different configuration. For deployment inputs, see [API Pulumi](pulumi/README.md) and the [GKE release process](../../infra/runbooks/ms5-release-automation.md).

## Example request and response

Use the [contract examples](../../packages/contracts/examples/README.md) for the wire format. Use the [offline examples](../../demo/offline/README.md) for a running browser and API. The [earlier integration record](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/services/api/README.md) preserves previous sample responses, rollout options and dated measurements.
