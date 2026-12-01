# ERE Google Cloud deployment (Pulumi)

**Phase 6 prepared configuration:** `modelContext=true` requires `onDemand=true`
for FRED access, exports `modelContextEnabled` and selects `/api/v3/ready` as the
startup probe. Existing bundle/pipeline resources remain in state. This is a
source/configuration change, not a deployed capability. Follow the
[ordered rollout/rollback](../../../infra/runbooks/phase6-model-rollout.md).

### Optional on-demand web rollout (not deployed)

Keep the existing promoted bundle and v1 startup probe so the frozen path
remains available. In the ERE stack, set `onDemand` to `true` and review the
preview before any deployment. This adds a runtime `FRED_API_KEY` reference
to the stack's existing FRED secret and `secretAccessor` for the ERE runtime
identity only. It does not grant new invocation access.

For an approved rollout:

1. Deploy the ERE revision first. Check authenticated `/api/v2/ready` and a
   real fit; readiness alone does not contact FRED.
2. Deploy a compatible Analysis API and web build from the same source revision
   with `ereOnDemand` still off. Check the existing frozen flow. If updating RAG
   to this branch as well, restore the matching
   [DVC index](../../../infra/runbooks/restore.md) before switching RAG traffic.
3. Set `ereOnDemand` to `true` on the API stack and redeploy it (and its
   Discussion Live worker if enabled). Submit an eligible claim through the
   hosted app and check both factual verdicts and the fitted sample.

To roll back on-demand routing, disable `ereOnDemand` on the API stack first.
This restores v1 routing. The ERE stack can then disable `onDemand` if needed.

Pulumi JavaScript program (project `antagonist-ere`) that owns all Google Cloud
infrastructure for ERE:

- the [Vertex AI pipeline](../vertexpipeline/README.md) that produces report
  bundles in a private Cloud Storage bucket ([pipeline.js](pipeline.js));
- the private [ERE report service](../README.md) on Cloud Run that serves one
  promoted bundle ([service.js](service.js)).

[index.js](index.js) holds configuration and wiring.
Deployment evidence: `dev` pipeline run `4640159590015565824` succeeded November
9, 2026 and the service logged its promoted bundle load. See the
[November 11 cloud record](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md).
No cloud ERE diagnostic request is recorded there; this guide is not a fresh
deployment/readiness check. Snapshot/select/validate produces in-sample context,
not held-out forecasts or W&B/Vertex MiniLM training. Pipeline GCS publication
does not establish independent recovery or publication of the separate DVC
candidates. Image source build commits were not recorded.

## What `pulumi up` creates

Always:

- the Cloud Run, Vertex AI, Artifact Registry, Cloud Storage, Secret Manager,
  Cloud Scheduler and IAM APIs (left enabled on destroy);
- an Artifact Registry Docker repository (default `antagonist-ere`, separate from
  the API stack's `antagonist`) for both images;
- a private bucket (default `<project>-ere-bundles`) with uniform bucket-level
  access, public access prevention enforced, object versioning on and no
  force-destroy;
- the `ere-pipeline` target of [ml/Dockerfile](../../../ml/Dockerfile) (the `ere`
  image plus the [step package](../vertexpipeline/ere_pipeline_steps/)), built for
  `linux/amd64` and pushed by digest;
- the service account `ere-pipeline` and its grants (see [IAM](#iam));
- the compiled spec [ere_pipeline.yaml](../vertexpipeline/ere_pipeline.yaml) with
  every `__ERE_PIPELINE_IMAGE__` replaced by the pushed image digest, uploaded as
  `gs://<bucket>/pipelines/ere_pipeline-<sha256[:12]>.yaml`;
- a **paused** Cloud Scheduler job `ere-pipeline-run` that submits a Vertex AI
  `PipelineJob` when run.

Only once a bundle is chosen (`bundleRun` or `bundlePath`):

- the ERE image ([services/ere/Dockerfile](../Dockerfile)), pushed by digest;
- a runtime service account `antagonist-ere-run` with no project roles;
- a Cloud Run v2 service on port 8003 with an `/api/v1/ready` startup probe and an
  `/api/v1/health` liveness probe. A revision whose bundle fails validation never
  becomes ready, so it never receives traffic.

Until then the stack has no `url` output, so the API stack's `ereStack` reference
fails clearly instead of pointing at a missing service.

The program reads the compiled pipeline spec at run time. `pulumi preview` and
`pulumi up` stop before any cloud change if it is missing, is not a single YAML
mapping, or lacks the image placeholder; recompile it as described in the
[pipeline README](../vertexpipeline/README.md).

## Prerequisites

- Node.js 20+ and the Pulumi CLI, logged in to Pulumi Cloud (organization
  `pamelafahimhlaing-gmail-com-org` for the shared stacks).
- Docker with buildx (included in Docker Desktop), running, for the image builds.
- `gcloud auth application-default login` and
  `gcloud auth application-default set-quota-project <project-id>`, with permission
  to manage project services, Cloud Run, Cloud Storage, Artifact Registry, IAM
  service accounts and policies, Secret Manager IAM and Cloud Scheduler. Creating
  a scheduler job that authenticates as `ere-pipeline` also requires
  `iam.serviceAccounts.actAs` on that account (project Owner has it).
- The FRED key in Secret Manager. By default the stack reuses
  `antagonist-api-fred-api-key`, which the [API stack](../../api/pulumi/README.md)
  creates in the same project. Deploy that stack first, or set `fredApiKey`.

## Deploy and promote

The full sequence, with no bundle files on your machine. These snippets use
Bash (for example Git Bash on Windows): `runCommand` emits a Bash command
containing `&&` and `sleep`, not PowerShell syntax. For an existing shared stack,
use `pulumi stack select` instead of `stack init`.

```sh
# 1. Pipeline infrastructure only (no bundle chosen yet)
npm ci
pulumi stack init pamelafahimhlaing-gmail-com-org/dev
pulumi up

# 2. Produce a candidate bundle in the cloud (resume, run, pause; see below)
eval "$(pulumi stack output runCommand)"

# 3. Review the run's validate step in Vertex AI > Pipelines > Runs, then promote it
pulumi config set bundleRun <pipeline job name>      # recorded run: 4640159590015565824
pulumi up

# 4. Connect the API (from services/api/pulumi)
pulumi config set ereStack pamelafahimhlaing-gmail-com-org/antagonist-ere/dev
pulumi up
```

`bundleRun` mounts `gs://<bucket>/ere/runs/<job>/selection` read-only at
`/app/ere-bundle` (Cloud Storage volume, second-generation execution environment),
builds the plain `runtime` image, and grants the runtime account
`roles/storage.objectViewer` on the bucket. There is no automatic promotion.
Changing `bundleRun` rolls out a new revision; setting the previous value back is
the rollback. Never rewrite files inside a promoted run directory.

Alternatively, `bundlePath` bakes a local bundle directory into the image (the
`cloudrun` target, with the directory passed as the named build context
`ere-bundle`). Relative paths resolve from the repository root. Set one of
`bundleRun` and `bundlePath`, never both.

Re-run `pulumi up` after recompiling the pipeline spec or changing `ml/` or
`services/ere/` so the images and scheduler request pick up the change.

## Start and inspect pipeline runs

The scheduler job is paused, so the schedule never fires. Cloud Scheduler refuses
to run a paused job (`FAILED_PRECONDITION: Job.state must be ENABLED for RunJob`),
so `runCommand` resumes the job, runs it, waits 15 seconds for dispatch and pauses
it again. In the console, the equivalent is **Resume**, **Force run**, then
**Pause**. A submitted pipeline run is unaffected by pausing. To run on the
schedule instead (default `0 6 1 * *`, `Etc/UTC`), set
`pulumi config set paused false`. The job never retries, so one trigger submits at
most one pipeline job. Your identity needs `cloudscheduler.jobs.run`, `resume` and
`pause` (for example `roles/cloudscheduler.admin`, or Owner).

The scheduler sends the substituted spec inline as `pipelineSpec` in the
[v1 `pipelineJobs.create`](https://cloud.google.com/vertex-ai/docs/reference/rest/v1/projects.locations.pipelineJobs/create)
request; the REST `templateUri` field accepts only Vertex Template Registry URIs,
not `gs://` paths. The uploaded spec object is the reviewable copy of exactly what
is submitted. The request is checked against Cloud Scheduler's 1 MB payload limit.

Each run writes:

```text
gs://<bucket>/ere/runs/<pipeline job name>/history/     # raw FRED responses + snapshot manifest
gs://<bucket>/ere/runs/<pipeline job name>/selection/   # manifest.json, profile.json, report.json
gs://<bucket>/pipeline-root/                            # Vertex pipeline root (task metadata)
gs://<bucket>/pipelines/                                # submitted specs
```

- Console: **Vertex AI > Pipelines > Runs**, then the newest `ere-bundle` run. The
  `validate` step's logs hold a JSON summary, including `bundle_gcs_uri` and an
  informational comparison with the reviewed stage 1 result.
- A failed `pipelineJobs.create` call (permission or spec error) appears in Cloud
  Scheduler's last attempt status and Cloud Logging, not in Vertex AI.
- `gcloud storage ls gs://<bucket>/ere/runs/` lists run directories.

## Access model

The ERE service is private: the stack grants no invoker access. The
[API stack](../../api/pulumi/README.md) adds a non-authoritative
`roles/run.invoker` member for the API runtime service account and sets
`ERE_API_URL`/`ERE_AUTH=google-id-token`. Do not add a `ServiceIamPolicy` or
`ServiceIamBinding` here; it would remove that grant. Project Owners and Editors
can also invoke the service through their basic roles. `node tester.js` calls it
with your `gcloud` identity token (default path `/api/v1/ready`; set `ERE_URL` to
skip the stack lookup).

## IAM

All grants are non-authoritative members.

| Account | Role | Scope | Why |
| --- | --- | --- | --- |
| `ere-pipeline` | `roles/aiplatform.user` | project | Scheduler calls `pipelineJobs.create` as this account; tasks create custom jobs and metadata |
| `ere-pipeline` | `roles/logging.logWriter` | project | Step logs |
| `ere-pipeline` | `roles/storage.objectAdmin` | bundle bucket | Pipeline root and run outputs through the `/gcs` FUSE mount |
| `ere-pipeline` | `roles/artifactregistry.reader` | this stack's repository | Read the pipeline image |
| `ere-pipeline` | `roles/iam.serviceAccountUser` | the account itself | Submitting a `PipelineJob` that runs as `ere-pipeline` requires `actAs` |
| `ere-pipeline` | `roles/secretmanager.secretAccessor` | the FRED secret | The `snapshot` step reads the key at run time |
| `antagonist-ere-run` | `roles/storage.objectViewer` | bundle bucket (only with `bundleRun`) | Read the mounted bundle |

Bucket-level grants cover every object in the bucket, so keep it limited to ERE
pipeline data.

Google-managed service agents (not created here):

- The **Cloud Scheduler service agent**
  (`service-<project-number>@gcp-sa-cloudscheduler.iam.gserviceaccount.com`) mints
  the OAuth token for `ere-pipeline`. It normally has
  `roles/cloudscheduler.serviceAgent`, which includes token creation. If runs fail
  with a token error before reaching Vertex AI, grant it
  `roles/iam.serviceAccountTokenCreator` on `ere-pipeline`.
- The **Vertex AI service agent** pulls the pipeline image; same-project
  repositories are readable by default.

## Configuration

| Key | Default | Notes |
| --- | --- | --- |
| `gcp:project` | required | Target project (already in `Pulumi.dev.yaml`) |
| `gcp:region` | `us-central1` | Region for every resource |
| `repositoryId` | `antagonist-ere` | Artifact Registry repository for both images |
| `bucketName` | `<project>-ere-bundles` | Globally unique bundle bucket |
| `fredSecretId` | `antagonist-api-fred-api-key` | Existing secret holding the FRED key (API stack) |
| `fredApiKey` | unset (secret) | If set, stored in a stack-owned secret `ere-pipeline-fred-api-key` and used instead |
| `vintage` | `2026-11-05` | Pipeline `vintage` parameter (FRED realtime date of the reviewed pilot) |
| `schedule` / `timeZone` | `0 6 1 * *` / `Etc/UTC` | Cron schedule, used only when not paused |
| `paused` | `true` | Keep the scheduler job paused; runs start only on demand |
| `bundleRun` | unset | Pipeline job name to serve from the bucket |
| `bundlePath` | unset | Local bundle directory to bake into the image instead |
| `serviceName` | `antagonist-ere` | Cloud Run service and runtime account prefix |
| `minInstances` / `maxInstances` | `0` / `2` | Autoscaling bounds |
| `cpu` / `memory` | `1` / `512Mi` | Container limits |
| `requestTimeout` | `30s` | Above the API's ERE budget (ten seconds unless the API stack sets `ereTimeoutSeconds`) |
| `acquisitionTimeoutSeconds` | unset (8) | Optional on-demand FRED acquisition limit, at most 110; sets `ERE_ACQUISITION_TIMEOUT_SECONDS`. Requires `onDemand`; keep it below the API's `ereTimeoutSeconds` |
| `logLevel` | `INFO` | Sets the service's `LOG_LEVEL` |

Outputs: `project`, `region`, `bucket`, `bundleRoot`, `pipelineRoot`,
`pipelineSpecUri`, `pipelineImage`, `pipelineServiceAccount`, `fredSecret`,
`schedulerJob`, `runCommand`; with a bundle also `url`, `serviceName`, `image`,
`serviceAccount` and `bundleSource`. The API stack reads `url`, `serviceName`,
`region` and `project`.

Stack files (`Pulumi.<stack>.yaml`) contain configuration and encrypted secret
values. Commit secret values only in their Pulumi-encrypted form.
`pulumi destroy` attempts to delete the bucket, but a nonempty bucket blocks its
deletion because `forceDestroy` is off; do not treat this as a retention policy
for an empty bucket or the other stack resources. The API stack's FRED secret
is external to this stack (only its member grant is removed).

## Cost

- Cloud Run scales to zero (`minInstances` 0).
- Vertex AI Pipelines: a per-run fee plus a few CPU-minutes of compute per run.
- Cloud Scheduler: three jobs per billing account are free each month; this stack
  adds one.
- Cloud Storage for small JSON bundles and noncurrent versions, and Artifact
  Registry storage for the images. No lifecycle rule deletes old runs or versions.

See the [Vertex AI](https://cloud.google.com/vertex-ai/pricing),
[Cloud Run](https://cloud.google.com/run/pricing) and
[Cloud Scheduler](https://cloud.google.com/scheduler/pricing) pricing pages.
