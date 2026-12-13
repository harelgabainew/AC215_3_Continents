# Credentials and local configuration

`just up` runs the [bundled demonstration](../../demo/offline/README.md) without account credentials or provider keys. Initial image builds can still need network access. Use [live startup](startup.md) for new inputs.

## FRED API key

Use your own [FRED API key](https://fred.stlouisfed.org/docs/api/api_key.html) for live observations, on-demand ERE histories and explicit catalog refreshes. If the root `.env` is absent, copy [the template](../../.env.example) to `.env`. Keep an existing local file intact. Set the real values privately.

## Environment variables

| Setting | Local live use |
| --- | --- |
| `FRED_API_KEY` | API, workers and ERE when fetching numerical observations |
| `JEV_API_KEY` | Semantic extraction, classification and review in the backend |
| `DISCUSSION_VERTEX_PROJECT`, `DISCUSSION_VERTEX_LOCATION` and `DISCUSSION_GENERATION_MODEL` | Authorized Vertex project, region and generation model |
| `DISCUSSION_ADC_PATH` | Path to Application Default Credentials mounted read-only into the local workers |
| `JEV_MIN_PROBABILITY` | [Routing floor](../../docs/engineering/ms4-review-safeguards.md) shared by API and workers |
| `RERANKER_MODEL_PATH` | Path inside RAG to the [restored model](../../artifacts/README.md) |

Configure the authorized project and run `gcloud auth application-default login` for local ADC. CLI sign-in and application credentials are separate. Follow [startup](startup.md) to verify mounts and readiness. Never paste expanded Compose configuration, bearer tokens or credential files into a report.

## Hosted identity

[Firebase](../../services/auth/pulumi/README.md) identifies the caller. Public access admits verified Google accounts. The [API](../../services/api/README.md#authentication-and-service-configuration) still validates the ID token and restricts saved jobs to their owner. A successful public health probe cannot establish sign-in or job access. The browser reads public Firebase configuration and the API origin from `/app-config.json`.

The [GKE application stack](../gke-apps/pulumi/README.md) configures the workload and task identities. The [standby Cloud Run stack](../../services/api/pulumi/README.md) uses service identity tokens for private downstream calls. Keep provider secrets in Secret Manager.

## Model access and downloads

The [local live overlay](../../compose.live.yaml) uses shadow reranking with the restored checkpoint. Hosted RAG uses active ordering and a [published model release](../../services/rag_api/README.md#reranker-releases-from-cloud-storage). A release manifest and the frozen embedding encoder have separate identities. Inspect readiness to verify what loaded.

## How credentials stay outside images

Keep secret files outside Git and container build contexts. Mount or inject credentials at runtime only where needed. Treat local administrators as able to inspect environment values. If a credential is exposed, replace it with its provider and review where it was used.

See [the earlier credential notes](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/infra/runbooks/credentials.md) for the historical Cloud Run configuration and frozen v1 profile.
