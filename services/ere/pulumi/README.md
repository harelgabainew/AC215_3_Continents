# ERE Google Cloud deployment (Pulumi)

Pulumi JavaScript program (project `antagonist-ere`) that deploys the private
[on-demand ERE service](../README.md) on Cloud Run. [index.js](index.js) holds
configuration and wiring; [service.js](service.js) the service itself.

**History:** until November 30, 2026 this stack also owned the Vertex AI bundle
pipeline (bucket, pipeline image, `ere-pipeline` account, paused scheduler job) and
served a promoted frozen bundle. The `dev` pipeline run `4640159590015565824` and
its served bundle are recorded in the
[November 11 cloud record](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md).

## One-time migration from the pipeline stack

The first `pulumi up` from this version deletes the pipeline resources. The bucket
(default `<project>-ere-bundles`) holds the recorded run outputs and has
`forceDestroy` off, so deleting a non-empty bucket fails and stops the update.
Merging to `main` runs [deploy-ere.yml](../../../.github/workflows/deploy-ere.yml)
automatically, so decide before merging:

- **Keep the bucket (recommended):** remove it from the stack state first, then
  preview. `pulumi state delete` lists any dependent resources it must remove from
  state with it; review that list before confirming.

  ```sh
  pulumi stack select pamelafahimhlaing-gmail-com-org/dev
  pulumi state delete 'urn:pulumi:dev::antagonist-ere::gcp:storage/bucket:Bucket::bundles'
  pulumi preview
  ```

- **Delete it:** empty it deliberately first. This removes the recorded run outputs.

The preview should also show the service switching to the FRED secret, the v2
readiness probe and no bundle mount.

## What `pulumi up` creates

- the Cloud Run, Artifact Registry, Secret Manager and IAM APIs (left enabled on
  destroy);
- an Artifact Registry Docker repository (default `antagonist-ere`, separate from
  the API stack's `antagonist`);
- the `runtime` image of [services/ere/Dockerfile](../Dockerfile), built for
  `linux/amd64` and pushed by digest;
- a runtime service account `antagonist-ere-run` with no project roles, and
  `roles/secretmanager.secretAccessor` on the FRED secret only;
- a Cloud Run v2 service on port 8003 with `FRED_API_KEY` from Secret Manager, an
  `/api/v2/ready` startup probe (configuration only, no FRED call) and an
  `/api/v1/health` liveness probe.

## Prerequisites

- Node.js 20+ and the Pulumi CLI, logged in to Pulumi Cloud (organization
  `pamelafahimhlaing-gmail-com-org` for the shared stacks).
- Docker with buildx (included in Docker Desktop), running, for the image build.
- `gcloud auth application-default login` and
  `gcloud auth application-default set-quota-project <project-id>`, with permission
  to manage project services, Cloud Run, Artifact Registry, IAM service accounts
  and Secret Manager IAM.
- The FRED key in Secret Manager. By default the stack reuses
  `antagonist-api-fred-api-key`, which the [API stack](../../api/pulumi/README.md)
  creates in the same project. Deploy that stack first.

## Deploy

```sh
npm ci
pulumi stack select pamelafahimhlaing-gmail-com-org/dev
pulumi up
# Connect the API (from services/api/pulumi)
pulumi config set ereStack pamelafahimhlaing-gmail-com-org/antagonist-ere/dev
pulumi up
```

## Access model

The service is private: this stack grants no invoker access. The
[API stack](../../api/pulumi/README.md) adds a non-authoritative
`roles/run.invoker` member for the API runtime service account and sets
`ERE_API_URL`/`ERE_AUTH=google-id-token`. Do not add a `ServiceIamPolicy` or
`ServiceIamBinding` here; it would remove that grant. Project Owners and Editors
can also invoke the service through their basic roles. `node tester.js` calls it
with your `gcloud` identity token (default path `/api/v2/ready`; set `ERE_URL` to
skip the stack lookup).

## Configuration

| Key | Default | Notes |
| --- | --- | --- |
| `gcp:project` | required | Target project (already in `Pulumi.dev.yaml`) |
| `gcp:region` | `us-central1` | Region for every resource |
| `repositoryId` | `antagonist-ere` | Artifact Registry repository |
| `fredSecretId` | `antagonist-api-fred-api-key` | Existing secret holding the FRED key (API stack) |
| `serviceName` | `antagonist-ere` | Cloud Run service and runtime account prefix |
| `minInstances` / `maxInstances` | `0` / `2` | Autoscaling bounds |
| `cpu` / `memory` | `1` / `512Mi` | Container limits. Each fit loads pandas and statsmodels; no cloud memory measurement is recorded yet |
| `requestTimeout` | `30s` | Above the API's ERE budget (ten seconds unless the API stack sets `ereTimeoutSeconds`) |
| `acquisitionTimeoutSeconds` | unset (8) | Optional FRED acquisition limit, at most 110; sets `ERE_ACQUISITION_TIMEOUT_SECONDS`. Keep it below the API's `ereTimeoutSeconds` |
| `logLevel` | `INFO` | Sets the service's `LOG_LEVEL` |

Outputs: `project`, `region`, `url`, `serviceName`, `image` and `serviceAccount`.
The API stack reads `url`, `serviceName`, `region` and `project`.

Stack files (`Pulumi.<stack>.yaml`) contain configuration and encrypted secret
values. Commit secret values only in their Pulumi-encrypted form. The FRED secret
is external to this stack (only its member grant is removed on destroy).

## Cost

Cloud Run scales to zero (`minInstances` 0). Each request fetches up to seven FRED
series and fits in-process; Artifact Registry stores the image. See the
[Cloud Run](https://cloud.google.com/run/pricing) pricing page.
