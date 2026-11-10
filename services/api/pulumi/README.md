# API Cloud Run deployment (Pulumi)

Pulumi JavaScript program that deploys [services/api](../README.md) to Google Cloud Run.
Status: deployment code only; no cloud deployment has been recorded yet.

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
npm install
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

`pulumi stack output url` prints the service URL. The service requires IAM
authentication unless `allowUnauthenticated` is `true`. `node tester.js [path]`
calls the deployed service with your `gcloud` identity token (default path
`/api/v1/health`; set `API_URL` to skip the stack lookup).

## Configuration

| Key | Default | Notes |
| --- | --- | --- |
| `gcp:project` | required | Target project |
| `gcp:region` | `us-central1` | Region for Cloud Run and Artifact Registry |
| `ragStack` | unset | Fully qualified RAG stack name; sets `RAG_API_URL`/`RAG_AUTH` and grants the API `run.invoker` on RAG. Set this or `ragApiUrl` |
| `ragApiUrl` | unset | Sets `RAG_API_URL` directly. Set this or `ragStack` |
| `fredApiKey`, `jevApiKey` | required (secret) | Stored in Secret Manager |
| `ereStack` | unset | Fully qualified ERE stack name; sets `ERE_API_URL`/`ERE_AUTH` and grants the API `run.invoker` on ERE |
| `dataStack` | unset | Fully qualified data stack name; adds Direct VPC egress with the Chroma client tag and sets `CHROMA_URL`. Subnet must be in `gcp:region` |
| `serviceName` | `antagonist-api` | Cloud Run service and secret name prefix |
| `repositoryId` | `antagonist` | Artifact Registry repository |
| `allowUnauthenticated` | `false` | Grants `roles/run.invoker` to `allUsers` |
| `minInstances` / `maxInstances` | `0` / `3` | Autoscaling bounds |
| `cpu` / `memory` | `1` / `1Gi` | Container limits |
| `requestTimeout` | `330s` | Above the API's 310-second response limit |
| `logLevel` | `INFO` | Sets `LOG_LEVEL` |

Stack files (`Pulumi.<stack>.yaml`) hold only encrypted secrets and may be committed.
`pulumi destroy` removes the service, secrets, service account and repository.
