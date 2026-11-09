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

The RAG service is **not** deployed by this program. Set `ragApiUrl` to a RAG API
reachable from Cloud Run; until it is, `/api/v1/ready` stays 503 and analyses fail.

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
pulumi config set ragApiUrl https://<rag-service-url>
pulumi config set --secret fredApiKey <key>
pulumi config set --secret jevApiKey <key>
pulumi up
```

`pulumi stack output url` prints the service URL. The service requires IAM
authentication unless `allowUnauthenticated` is `true`. `node tester.js [path]`
calls the deployed service with your `gcloud` identity token (default path
`/api/v1/health`; set `API_URL` to skip the stack lookup).

## Configuration

| Key | Default | Notes |
| --- | --- | --- |
| `gcp:project` | required | Target project |
| `gcp:region` | `us-central1` | Region for Cloud Run and Artifact Registry |
| `ragApiUrl` | required | Sets `RAG_API_URL` |
| `fredApiKey`, `jevApiKey` | required (secret) | Stored in Secret Manager |
| `serviceName` | `antagonist-api` | Cloud Run service and secret name prefix |
| `repositoryId` | `antagonist` | Artifact Registry repository |
| `allowUnauthenticated` | `false` | Grants `roles/run.invoker` to `allUsers` |
| `minInstances` / `maxInstances` | `0` / `3` | Autoscaling bounds |
| `cpu` / `memory` | `1` / `1Gi` | Container limits |
| `requestTimeout` | `330s` | Above the API's 310-second response limit |
| `logLevel` | `INFO` | Sets `LOG_LEVEL` |

Stack files (`Pulumi.<stack>.yaml`) hold only encrypted secrets and may be committed.
`pulumi destroy` removes the service, secrets, service account and repository.
