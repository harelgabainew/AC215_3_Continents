# RAG service Google Cloud deployment (Pulumi)

Deployment evidence: search through the `dev` stack API was recorded November
11, 2026 with `RERANKER_MODE=off` in the
[cloud record](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md).
This is not a new availability check or evidence of cloud MiniLM inference.

Pulumi JavaScript program (project `antagonist-rag`) that deploys the
[RAG metadata search service](../README.md) (`services/rag_api`, the compose
`rag_api` service) to Cloud Run as a private service that queries the Chroma
server owned by the [data stack](../../data/pulumi/README.md).
[index.js](index.js) holds configuration and resources.

## Data stack reference

Config `dataStack` (required) is the fully qualified data stack name, for example
`pamelafahimhlaing-gmail-com-org/antagonist-data/dev`. Through a StackReference
this stack reads `chromaUrl`, `network`, `subnetwork`, `chromaClientTag`,
`ragImage`, `project` and `region`.

This stack builds no image. By default it deploys the data stack's `ragImage`
([services/rag_api/Dockerfile](../Dockerfile), target `cloudrun`), which the data
stack builds and pushes for the ingest job. That target is `runtime` with the
pinned embedding model baked in (`HF_HOME=/app/hf-cache`) and Hugging Face offline
(`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`), about 1.6 GB larger uncompressed
(about 0.9 GB compressed). The Chroma collection name is derived from the
catalog, chunking policy and embedding revision baked into the code.
`/ready` returns 503 if that policy-derived collection is absent or incomplete. Builds
with unchanged catalog/embedding/document identities may reuse the index; image
digest equality is not a readiness condition. If catalog, chunking or embedding
identities change:

1. `pulumi up` in `services/data/pulumi` (rebuilds the image, updates the job);
2. rerun the ingest job (`eval "$(pulumi stack output ingestCommand)"` there);
3. `pulumi up` here.

For a model-only restoration with unchanged index identities, supply the tested
`imageDigest` instead. The `cloudrun-reranker` Docker target adds only the eight
approved export files through a named build context, checks the manifest hash
and validates every file against the serving code. It retains the pinned,
offline embedding cache. This path does not update the data stack or rerun
ingestion. Follow the [existing-team release handoff](../../../infra/runbooks/discussion-cloud-handoff.md)
for the approved v1 model, build command, state access and rollback gates.

## Automatic reranker releases (optional)

Not yet deployed: `Pulumi.dev.yaml` does not set it, the bucket does not exist
yet, and this path has not run in the cloud. Only the offline tests below cover it.

Set `rerankerReleaseUri` (`gs://BUCKET` or `gs://BUCKET/PREFIX`, no trailing
slash) to let the service load reranker weights that the training pipeline
publishes, without rebuilding the image. The service reads
`<uri>/current.json` once at startup, after the baked model loads and before the
port opens, so an instance that cold-starts from zero serves the current release
from its first request. Nothing runs in the background between
requests. Later checks happen when the pipeline calls the service's refresh
endpoint (below) or when a new instance starts. It downloads a release only when
the pointer names a new manifest, checks its hash, and loads it through the same
`validate_artifact` gate as a baked model. Until a release loads, and after any
failed check, the current model keeps serving: the image's baked model, if any,
the previous release, or none (retrieval order). See the
[service README](../README.md#reranker-releases-from-cloud-storage) for the
pointer format, status fields and limits. This path skips the manual image build and
parity steps of the [cloud handoff](../../../infra/runbooks/discussion-cloud-handoff.md),
so the bucket's write access decides what the service serves.

With the URI set, this stack:

- requires `rerankerMode` `shadow` or `active`; a URI with `off` is rejected,
  because the service would ignore it. `imageDigest`,
  `rerankerManifestSha256` and `rerankerModelVersion` become optional; if
  given, they are validated as before and the image's model is the fallback.
  Without `imageDigest` the data stack's `cloudrun` image has no baked
  reranker, so `/ready` shows a `FileNotFoundError` load error until a release loads;
- sets `RERANKER_RELEASE_URI` on the container, and `RERANKER_REFRESH_INVOKERS`
  (the `rerankerRefreshInvokers` emails, comma-joined) when that list is set;
- grants the runtime account `roles/storage.objectViewer` on that bucket only,
  with a non-authoritative `gcp.storage.BucketIAMMember` (other bindings on the
  bucket are kept). With a prefix, an IAM condition limits the grant to
  `resource.name.startsWith("projects/_/buckets/BUCKET/objects/PREFIX/")`. IAM
  conditions need uniform bucket-level access on the bucket. The service reads
  named objects only and never lists the bucket. The bucket itself belongs to
  the pipeline; this stack does not create it.

Refresh endpoint: with `rerankerRefreshInvokers` set, the service enables
`POST /internal/reranker/refresh`, which runs one check inside the request. The
setting is an optional non-empty list of service-account emails, each matching
`^[a-z0-9-]+@[a-z0-9-]+\.iam\.gserviceaccount\.com$`, and it requires
`rerankerReleaseUri`. For example:

```bash
pulumi config set --path 'rerankerRefreshInvokers[0]' reranker-pipeline@PROJECT.iam.gserviceaccount.com
```

This stack grants no `roles/run.invoker`. The reranker pipeline stack adds its own
non-authoritative `ServiceIamMember` on this service, the same pattern as the API
stack; never use `ServiceIamPolicy` or `ServiceIamBinding` here, because they
would remove the API's invoker grant. The service checks the caller's email
against the list as defence in depth behind Cloud Run IAM; see the
[service README](../README.md#refreshing-a-running-instance) for the status codes,
serialization and logs. Without the list the endpoint answers 404. A refresh
reaches only the instance that serves it.

Trade-offs: release files are kept in Cloud Run's in-memory `/tmp` (counted
against `memory`) next to the loaded models; during a swap the old and new files
and both models are held at once. The startup check adds to every cold
start: each socket operation times out after 30 s and no new connection or body
read starts after 60 s, so a stalled bucket fails within about 30 s and a slow
download is cut off at roughly 60 to 90 s. That is not a hard bound (connection
setup, headers and chunk framing are limited only per operation), and the local
load and hash check of a downloaded model come on top (not measured in the
cloud). A check with an unchanged pointer is
one small read, and nothing is downloaded when the pointer names the manifest
already loaded. The startup probe allows 240 s, but cold starts were measured at
50 to 62 s (see [Startup and probes](#startup-and-probes)) and the API's RAG
timeout is 60 s, so a startup download makes it more likely that the first request
after scale-from-zero exceeds that timeout. The refresh call runs inside a
request, so it gets CPU under request-based billing; callers need a client timeout
of about 120 s, the service's request timeout. Other
running instances keep their release until they restart, so with `maxInstances`
2 they can briefly serve different releases. An idle instance does no background
work, which suits `minInstances` 0 (the stack default; the `dev` stack sets 1
until January 4, 2027, see [Operations and cost](#operations-and-cost)).

## What `pulumi up` creates

- the runtime service account `antagonist-rag-run` with no project roles (and,
  only with `rerankerReleaseUri`, read access to that release bucket);
- the Cloud Run v2 service `antagonist-rag` (config `serviceName`):
  - port 8001, second-generation execution environment, startup CPU boost on;
  - 0 to 2 instances by default (scales to zero), 2 vCPU, 8 GiB, concurrency
    10 per instance, 120 s request timeout. The `dev` stack keeps one
    instance warm until January 4, 2027 (see
    [Operations and cost](#operations-and-cost));
  - environment `CHROMA_URL` (from the data stack), `RERANKER_MODE`,
    `RERANKER_MODEL_PATH` (non-off modes), `RERANKER_RELEASE_URI` (only with
    `rerankerReleaseUri`), `RERANKER_REFRESH_INVOKERS` (only with
    `rerankerRefreshInvokers`) and `LOG_LEVEL`. `HF_HOME` is not set here: the image sets it to the baked cache,
    and overriding it would break offline loading;
  - Direct VPC egress on the data stack's subnet with its `chroma-client` tag.

Memory: the float32 weights count against the limit. The model files are in the
image, not in Cloud Run's in-memory filesystem. The ingest job, which loads the
same model, ran out of memory at 4Gi when it still downloaded the files into that
filesystem, so 8Gi stays the default; it can likely be lowered now, but measure
first.

`RERANKER_MODE` defaults to `off` (compose defaults to `active`). The normal
`cloudrun` image has no trained reranker. The optional `cloudrun-reranker` image
bundles it; enabling `shadow` or `active` requires either a same-project immutable
`imageDigest`, `rerankerManifestSha256` and `rerankerModelVersion` in this stack,
or a `rerankerReleaseUri` (see [Automatic reranker releases](#automatic-reranker-releases-optional)).

## Network

The tag is what the Chroma VM's firewall admits on TCP 8000; Chroma has no
authentication of its own (see the data stack's access model). Egress is
`PRIVATE_RANGES_ONLY`, so only traffic to the VPC's private range uses the subnet;
other public traffic keeps Cloud Run's normal internet path, so no Cloud NAT is
needed. Hugging Face is not contacted at runtime: the model is in the image and
the image sets Hugging Face offline mode. With `rerankerReleaseUri`, the service
also calls `storage.googleapis.com` over that public path and the metadata server
for its token.

## Startup and probes

The model loads in the FastAPI lifespan, before uvicorn opens the port. The
startup probe is therefore a TCP check on 8001 that allows up to 240 s. There is
no liveness probe on `/ready`: it returns 503 while the index is incomplete, and
that should not restart instances.

A cold start is image start plus model load from the image; nothing is
downloaded. Previously each cold start downloaded the model from Hugging Face: the
ingest job took about 25 s for download plus load in us-central1, a service cold
start was observed at about 62 s, past the 60 s that the API's RAG client
([retrieval.py](../../api/src/antagonist_api/retrieval.py)) gives each `/search`
call (less if the 300 s analysis budget is nearly spent), and parallel instances
were rate limited (HTTP 429) by Hugging Face.

The cold start with the baked model was read from Cloud Logging for the `dev`
stack on November 28, 2026 (times in UTC):

- Eight instance starts from November 25 to 28 took 50 to 62 s from
  `Starting new instance` to a passed startup probe: three near 50 s and five
  near 61 s.
- Model loading (`startup_completed` `duration_ms`) took 5 to 8 s in the 25 most
  recent starts (November 18 to 28). In the one start read line by line
  (November 28, 17:29), 53.7 s passed before uvicorn's first log line, so most
  of a cold start comes before application startup. The logs do not separate
  image start from Python imports within that time.
- Three of the eight starts outlasted the API's 60 s `/search` timeout. The API
  logged `rag_search_failed` with `ReadTimeout` after 60.1 s on November 27 at
  17:55 and November 28 at 11:38 and 17:30, and the first request after idling
  returned 503 (`/api/v1/ready` twice, `/api/v1/analyze` once).

The `dev` stack keeps one instance warm for now; see
[Operations and cost](#operations-and-cost). The startup time itself is
unchanged.

## Access model

The service is private: IAM authentication is required, `allUsers` has no access,
and this stack grants `roles/run.invoker` to nobody. Only the API calls RAG (the
web app calls only the API's `/api/v1/*`), so the API is meant to be its only
invoker:

- The [API stack](../../api/pulumi/README.md)'s `ragStack` config grants the API
  runtime service account `roles/run.invoker` on this service, as `ereStack` does
  for ERE, and sets the API's `RAG_API_URL` to this stack's `url` and
  `RAG_AUTH=google-id-token`.
- With `RAG_AUTH` set, the API's RAG client
  ([retrieval.py](../../api/src/antagonist_api/retrieval.py)) attaches a
  metadata-server ID token whose audience is this service's URL, using the shared
  helper [id_tokens.py](../../api/src/antagonist_api/id_tokens.py) that the ERE
  client also uses.

Project Owners and Editors can still invoke it through their basic project roles,
which is what `tester.js` relies on.

## Prerequisites

- The data stack deployed and its ingest job run successfully; otherwise `/ready`
  returns 503.
- Node.js 20+ and the Pulumi CLI, logged in to Pulumi Cloud (organization
  `pamelafahimhlaing-gmail-com-org`).
- `gcloud auth application-default login` and
  `gcloud auth application-default set-quota-project <project-id>`, with permission
  to manage Cloud Run and IAM service accounts, and `iam.serviceAccounts.actAs` on
  the runtime account (project Owner has both).
- No Docker: nothing is built here.

## Deploy and test

```sh
npm ci
pulumi stack init pamelafahimhlaing-gmail-com-org/dev
pulumi config set dataStack pamelafahimhlaing-gmail-com-org/antagonist-data/dev   # already in Pulumi.dev.yaml
pulumi up
node tester.js            # GET /ready
```

`node tester.js [path]` (default `/ready`) calls the service with
`gcloud auth print-identity-token`; your identity needs `roles/run.invoker` on the
service or project (Owner and Editor include it). Set `RAG_URL` to skip the stack
lookup. To try a search:

```sh
curl -X POST "$(pulumi stack output url)/search" \
  -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  -H "Content-Type: application/json" \
  -d '{"query": "unemployment rate", "top_k": 5}'
```

## Configuration

| Key | Default | Notes |
| --- | --- | --- |
| `gcp:project` | required | Target project |
| `gcp:region` | `us-central1` | Must match the data stack's region |
| `dataStack` | required | Fully qualified data stack name |
| `serviceName` | `antagonist-rag` | Cloud Run service name |
| `minInstances` / `maxInstances` | `0` / `2` | Autoscaling bounds; `dev` sets `minInstances` to `1` until January 4, 2027 |
| `cpu` / `memory` | `2` / `8Gi` | Container limits; see the memory note above |
| `concurrency` | `10` | Requests per instance |
| `requestTimeout` | `120s` | Above the API's 60 s per-search timeout |
| `imageDigest` | unset | Tested `region-docker.pkg.dev/<same project>/...@sha256:...`; overrides the data image without changing ingestion |
| `rerankerMode` | `off` | `off`, `shadow` or `active`; non-off requires complete promotion provenance or `rerankerReleaseUri` |
| `rerankerManifestSha256`, `rerankerModelVersion` | unset | Approved manifest SHA-256 and `cross-encoder-<weight hash prefix>`; required with `imageDigest` for non-off unless `rerankerReleaseUri` is set |
| `rerankerReleaseUri` | unset | `gs://BUCKET` or `gs://BUCKET/PREFIX` holding `current.json` and releases; needs non-off mode; adds a bucket-scoped read grant |
| `rerankerRefreshInvokers` | unset | Non-empty list of service-account emails (`name@project.iam.gserviceaccount.com`) allowed to call `POST /internal/reranker/refresh`; becomes `RERANKER_REFRESH_INVOKERS`; requires `rerankerReleaseUri`; grants no IAM role |
| `rerankerModelPath` | `/app/artifacts/series-reranker-v1` | Image-local export; traversal outside `/app` rejected |
| `logLevel` | `INFO` | Sets `LOG_LEVEL` |

Outputs: `url`, `serviceName`, `region`, `project`, `serviceAccount`, `image` and
`chromaUrl`, `rerankerMode`, `rerankerModelVersion`, `rerankerManifestSha256` and
`rerankerReleaseUri` (`unset` when not configured) and `rerankerRefreshInvokers`
(an empty list when not configured). The removed `rerankerReleasePollSeconds`
setting is ignored by the program.

Offline checks: `npm test` (syntax check, then `node --test tests/*.test.js`,
including the release-location validation and the mocked bucket grant).

## Operations and cost

- Cloud Run bills only while instances run; with `minInstances` 0 an idle service
  costs nothing, but each request after idling pays a cold start. See the
  [Cloud Run pricing](https://cloud.google.com/run/pricing) page.
- Warm instance on `dev` (decision by Pam, November 28, 2026):
  [Pulumi.dev.yaml](Pulumi.dev.yaml) sets `minInstances` to `1` so the first
  request after idling stops timing out (see
  [Startup and probes](#startup-and-probes)). It stays on until grades are out
  on January 4, 2027; delete the setting after that to return to scale-to-zero.
  The cost is estimated at about US$2 a day for 2 vCPU and 8 GiB kept idle. That
  figure is an estimate and has not been checked against the billing report.
- Billing: the project is charged to Pam's course credit. At 90% of that credit
  she will ask Martin and Harel to switch the project to their billing account
  (`gcloud billing projects link <project> --billing-account=<their account>`).
  Nothing switches automatically. This records Pam's plan, not an agreement by
  Martin or Harel.
- Startup and search logs (`startup_completed`, `search_completed`,
  `index_incomplete`) are in Cloud Logging under the service.
- `pulumi destroy` removes the service and its runtime account; the image, Chroma
  and the index belong to the data stack.
