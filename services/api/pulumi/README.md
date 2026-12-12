# API Cloud Run deployment (Pulumi)

**Phase 6 prepared configuration:** `ereModelContext=true` requires an ERE stack
exporting `modelContextEnabled=true`; it supplies the same flag to API/private
workers. Default is false. The generation context default and dev candidate
configuration are 131072; this source change has not been applied. Existing
resources, secrets and IAM remain. See the
[ordered rollout/rollback](../../../infra/runbooks/phase6-model-rollout.md).

**December 1 Phase 5 configuration:** optional `phase5ReportsEnabled` and
`claimAssessmentEnabled` (both false by default) set `PHASE5_REPORTS_ENABLED` and
`CLAIM_ASSESSMENT_ENABLED` on the API and private workers. The first requires
Discussion infrastructure, Discussion and synthesis; the second also requires
Claim preparation and its existing dispatch/provider prerequisites. Configuration
tests verify matching values and rejected incomplete settings. No stack config
was changed and no preview/apply was run for Phase 5. Dockerfiles/dependencies are
unchanged; publish tested API/frontend images together with generated contracts.
See the [local validation report](../../../docs/milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md).

Optional Discussion infrastructure is documented in the
[Discussion operations runbook](../../../infra/runbooks/discussion.md). It is
disabled by default and adds no resources to existing stacks until explicitly
configured. Use `npm ci && npm test` here for configuration/resource-graph checks
with mocks; these checks require no cloud credentials and do not deploy.
The [existing-team cloud handoff](../../../infra/runbooks/discussion-cloud-handoff.md)
records actual backend access requirements, exact rollback identities and the
sequence for the shared project; it does not claim that a preview or apply ran.
Since November 29, 2026 the `dev` stack has these resources, with Discussion,
dispatch and synthesis enabled; see the
[deployment record](../../../docs/milestones/ms4/evidence/discussion-cloud-deploy-2026-11-29/README.md).
To turn it off, set the switches to `false`. Never remove `discussionInfrastructure`.

The `imageDigest` setting accepts a full tested `registry/image@sha256:...`
reference and bypasses rebuilding during promotion. Otherwise `releaseTag` and
`sourceRevision` can record release metadata on a build. Existing deployments
already consume image digests. `concurrency` optionally sets API concurrency;
leaving it unset retains the previous Cloud Run configuration.
On a stack with an older managed `api-image` resource, inspect the preview for
resource removal before enabling the override; the handoff explains the required
state-aware retention transition. A dirty-tree manifest remains necessary for
an uncommitted build even when a Git revision label is set.

Pulumi JavaScript program that deploys [services/api](../README.md) to Google Cloud Run.
Deployment evidence: `dev` stack `/health`, `/ready` and `/analyze` checks were
recorded November 11, 2026 in the [cloud record](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md),
not rerun for this guide. That record identifies image digests, not source build
commits, and the downstream cloud RAG had `RERANKER_MODE=off`.

`pulumi up` creates:

- the Cloud Run, Artifact Registry and Secret Manager APIs (left enabled on destroy);
- an Artifact Registry Docker repository (default `antagonist`);
- the `runtime` target of [services/api/Dockerfile](../Dockerfile), built from the
  repository root for `linux/amd64` and pushed by digest;
- Secret Manager secrets for `FRED_API_KEY` and `JEV_API_KEY`;
- a runtime service account that can read only those two secrets;
- a Cloud Run v2 service on port 8000 with `/api/v1/health` startup and liveness probes.

When `ereStack` is set, it also reads the [ERE stack](../../ere/pulumi/README.md)
outputs, grants the API runtime service account `roles/run.invoker` on the private
ERE Cloud Run service, and sets `ERE_API_URL` (the ERE service URL) and
`ERE_AUTH=google-id-token` so the API attaches a metadata-server ID token to each
ERE call. No other identity is granted access by these stacks. Deploy the ERE
stack first. Without `ereStack`, `ERE_API_URL` is unset and statistical context
is disabled.

When `dataStack` is set, it reads the [data stack](../../data/pulumi/README.md)
outputs and attaches the service to that VPC with Direct VPC egress
(`PRIVATE_RANGES_ONLY`, so public endpoints keep their normal internet path),
tagged with the data stack's `chromaClientTag` so the Chroma firewall admits it.
It also sets `CHROMA_URL`. The API code does not read `CHROMA_URL` today (RAG
does, through `services/rag_api`); the variable and network path are in place for
direct use or a co-located RAG. Without `dataStack`, the service has no VPC access
and `CHROMA_URL` is unset.

When `authStack` is set, it reads the [auth stack](../../auth/pulumi/README.md)
outputs and sets `AUTH_MODE=firebase`, `FIREBASE_PROJECT_ID` (the stack's
`audience`), `AUTH_ACCESS_POLICY` (its `accessPolicy`, defaulting to `allowlist` for older stacks) and `AUTH_ALLOWED_EMAILS` (its `allowedEmails`, comma-separated).
`/api/v1/ready`, `/api/v1/examples` and `/api/v1/analyze` then require a Firebase
ID token from a verified Google account. The `allowlist` policy additionally requires email membership; `public` admits any verified Google account. `/api/v1/health` and the
generated `/docs`, `/redoc` and `/openapi.json` remain public at the application
layer. Cloud Run's IAM check accepts only Google identity
tokens for granted accounts and would reject every Firebase token before the API
sees it, so with `authStack` the service also allows unauthenticated invocation
(`allowUnauthenticated` defaults to `true`) and the API enforces sign-in. Without
`authStack`, no token is checked by the API and the service stays IAM-only.

`corsOrigins` (a list) sets `CORS_ALLOWED_ORIGINS` for browsers that call the API
directly from another origin, such as the Firebase Hosting frontend. The default
`["*"]` allows any origin: access is controlled by the Firebase ID token, and the
API uses no cookies. Set `[]` for no CORS headers, or a list of origins to restrict.

The RAG service is **not** deployed by this program. Set exactly one of:

- `ragStack`: the [RAG stack](../../rag_api/pulumi/README.md)'s fully qualified
  name. It sets `RAG_API_URL` from that stack's `url` and `RAG_AUTH=google-id-token`,
  and grants only this service's runtime account `roles/run.invoker` on the
  private RAG service. The API's RAG client then attaches a metadata-server ID
  token (audience = the RAG URL) to each search, as it does for ERE. Only the API
  calls RAG; the web app calls only `/api/v1/*` on the API.
- `ragApiUrl`: any other RAG API URL reachable from Cloud Run.

Until RAG answers, `/api/v1/ready` stays 503 and analyses fail.

## Prerequisites

Node.js 20+, the Pulumi CLI, Docker with buildx (included in Docker Desktop), and `gcloud auth application-default login`
with permission to manage Cloud Run, Artifact Registry, Secret Manager, IAM service
accounts and project services.

## Deploy

From this directory:

```powershell
npm ci
pulumi stack init dev
pulumi config set gcp:project <project-id>
pulumi config set gcp:region us-central1
pulumi config set ragStack <org>/antagonist-rag/<stack>   # or: ragApiUrl https://<rag-service-url>
pulumi config set --secret fredApiKey <key>
pulumi config set --secret jevApiKey <key>
# Optional, after deploying services/ere/pulumi:
pulumi config set ereStack <org>/antagonist-ere/<stack>
pulumi up
```

### Chroma access

Deploy the [data stack](../../data/pulumi/README.md) first, in the same region as this stack (its subnet
must be in `gcp:region`). Then, from this directory:

```powershell
pulumi config set dataStack <org>/antagonist-data/<stack>
pulumi up
```

`pulumi stack output chromaUrl` prints the internal Chroma URL (empty without
`dataStack`).

### Sign-in (Firebase)

Deploy the [auth stack](../../auth/pulumi/README.md) first. Then, from this
directory:

```powershell
pulumi config set authStack pamelafahimhlaing-gmail-com-org/antagonist-auth/dev
pulumi up   # rebuilds the image and rolls out a revision with AUTH_* set
```

Get a Firebase ID token with `node token-helper.js` in `services/auth/pulumi`, then:

```powershell
$env:API_TOKEN = '<Firebase ID token>'
node tester.js /api/v1/examples
Remove-Item Env:\API_TOKEN
```

`/api/v1/health` stays open for Cloud Run's probes. To change who has access,
edit `accessPolicy` or (under `allowlist`) `allowedEmails` and run `pulumi up` in the auth stack, then `pulumi up` here:
The access environment changes, so a new revision rolls out. Tokens are bearer
credentials; tester.js never prints them.

### Calling the service

`pulumi stack output url` prints the service URL. Without `authStack`, the service
requires IAM authentication unless `allowUnauthenticated` is `true`. `node
tester.js [path]` calls the deployed service (default path `/api/v1/health`; set
`API_URL` to skip the stack lookup). It sends `API_TOKEN` when set (a Firebase ID
token, needed with `authStack`), otherwise your `gcloud` identity token, which
works only without `authStack`.

## Configuration

| Key | Default | Notes |
| --- | --- | --- |
| `gcp:project` | required | Target project |
| `gcp:region` | `us-central1` | Region for Cloud Run and Artifact Registry |
| `ragStack` | unset | Fully qualified RAG stack name; sets `RAG_API_URL`/`RAG_AUTH` and grants the API `run.invoker` on RAG. Set this or `ragApiUrl` |
| `ragApiUrl` | unset | Sets `RAG_API_URL` directly. Set this or `ragStack` |
| `fredApiKey`, `jevApiKey` | required (secret) | Stored in Secret Manager |
| `ereStack` | unset | Fully qualified ERE stack name; sets `ERE_API_URL`/`ERE_AUTH` and grants the API `run.invoker` on ERE |
| `ereOnDemand` | `false` | Use v2 for eligible historical relationships. Requires `ereStack` with `onDemandEnabled=true` and a compatible frontend. See the [ERE rollout](../../ere/pulumi/README.md#optional-on-demand-web-rollout-not-deployed). |
| `ereTimeoutSeconds` | unset (10) | Optional ERE wait for the API and Discussion worker, at most 120; sets `ERE_TIMEOUT_SECONDS`. Requires `ereStack`; keep the ERE stack's `requestTimeout` above it |
| `dataStack` | unset | Fully qualified data stack name; adds Direct VPC egress with the Chroma client tag and sets `CHROMA_URL`. Subnet must be in `gcp:region` |
| `serviceName` | `antagonist-api` | Cloud Run service and secret name prefix |
| `repositoryId` | `antagonist` | Artifact Registry repository |
| `authStack` | unset | Fully qualified auth stack name; sets `AUTH_MODE=firebase`, `FIREBASE_PROJECT_ID` `AUTH_ACCESS_POLICY` and `AUTH_ALLOWED_EMAILS` |
| `corsOrigins` | `["*"]` | Browser origins allowed by CORS (`CORS_ALLOWED_ORIGINS`); `*` allows any, `[]` sends no CORS headers |
| `allowUnauthenticated` | `true` with `authStack`, else `false` | Grants `roles/run.invoker` to `allUsers`. With `authStack`, `false` makes Cloud Run reject Firebase tokens (warning); without it, `true` leaves the API fully open |
| `minInstances` / `maxInstances` | `0` / `3` | Autoscaling bounds |
| `cpu` / `memory` | `1` / `1Gi` | Container limits |
| `requestTimeout` | `330s` | Above the API's 310-second response limit |
| `logLevel` | `INFO` | Sets `LOG_LEVEL` |

Stack files (`Pulumi.<stack>.yaml`) contain configuration and encrypted secret
values. Commit secret values only in their Pulumi-encrypted form.
`pulumi destroy` removes the service, secrets, service account and repository.

## Phase 4 preparation switches

`discussionPreparationEnabled` and `claimPreparationEnabled` default false. Both use the existing private worker, queue, reconciler and named database. Enabled preparation requires dispatch, an unpaused reconciler and hosted generation configuration, independently of role synthesis. `discussionStandby: true` allows a paused reconciler while users are served by another copy ([infra/gke-apps](../../../infra/gke-apps/pulumi/README.md)); `dev` is a standby since December 11, 2026, and needs `discussionReconcilerPaused: false` again before users return. API and worker share flags and preparation budgets. Follow the [preview/activation/rollback runbook](../../../infra/runbooks/preparation-rollout.md); current verification is offline, with no cloud apply.
