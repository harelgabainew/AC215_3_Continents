# Cloud Run data infrastructure

This stack owns the VM-backed Chroma service and ingestion job for the Cloud Run environment. The [GKE application stack](../../../infra/gke-apps/pulumi/README.md) manages the separate Chroma workload used by the public application. Verify the target environment before running ingestion or restore.

## Resources

- a private VPC and firewall ([network.js](network.js));
- the Chroma vector store, the same `chromadb/chroma` image as the compose `chroma`
  service, on a Compute Engine VM ([chroma.js](chroma.js));
- a Cloud Run job that runs what the compose `ingest` service runs,
  `python -m services.rag_api.ingest`, against that Chroma server
  ([ingest.js](ingest.js)). Its image has the embedding model baked in and runs
  Hugging Face offline, so the job downloads no model files.

[index.js](index.js) holds configuration and wiring.
Deployment evidence: the `dev` stack Chroma VM was observed running on November
11, 2026; ingest execution `antagonist-ingest-xd2v6` succeeded November 10. See
the [cloud record](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md),
which preserves that run's image identities and access checks.

## Access model

Chroma has no authentication of its own, so the network is its boundary:

- The VM has no external IP. Its only ingress rule allows TCP 8000 from workloads
  carrying the network tag `chroma-client` (config `chromaClientTag`).
- These workloads carry that tag, all through Cloud Run Direct VPC egress on this
  stack's subnet:
  - the ingest job (this stack);
  - the RAG service ([RAG stack](../../rag_api/pulumi/README.md));
  - the API service, once the API stack sets `dataStack` (see the
    [API stack README](../../api/pulumi/README.md)).
- All use egress `PRIVATE_RANGES_ONLY`, so only traffic to the VPC's private range
  goes through the subnet. Public calls (Jev, FRED, ERE) keep Cloud Run's normal
  internet path, so no Cloud NAT is needed. Hugging Face is not contacted at
  runtime: the model is in the image.
- The VM pulls the Chroma image through an Artifact Registry remote repository
  (`dockerhub`, a Docker Hub proxy) over Private Google Access.

In compose, the RAG service (`services/rag_api`) is the component that queries
Chroma; the API does not read `CHROMA_URL` today.

## What `pulumi up` creates

- the Compute Engine, Cloud Run, Artifact Registry and IAM APIs (left enabled on
  destroy);
- the VPC `antagonist-data` with one subnet (default `10.20.0.0/24`, Private Google
  Access on) and its firewall rules;
- an Artifact Registry repository `antagonist-data` for the RAG image, and the
  remote repository `dockerhub`;
- the VM `chroma` (default `e2-micro`, Container-Optimized OS, Shielded VM) at the
  static internal address `10.20.0.10`, with its data on a separate 10 GB
  standard persistent disk mounted at `/data` in the container. The disk and the
  address survive VM replacement;
- the service account `chroma-vm` (log and metric writing, read on `dockerhub`);
- the RAG image ([services/rag_api/Dockerfile](../../rag_api/Dockerfile), target
  `cloudrun`), built for `linux/amd64` and pushed by digest. `cloudrun` is the
  compose/CI `runtime` target plus the pinned embedding model, cached at build time
  under `HF_HOME=/app/hf-cache` with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`
  set, so the image is about 1.6 GB larger uncompressed (about 0.9 GB compressed)
  and neither the job nor the RAG service downloads the model (no Hugging Face
  rate limits). Do not set `HF_HOME` on the job or service; it would hide the
  baked cache. The model is downloaded in its own Dockerfile stage that copies only
  the modules `prefetch_model.py` imports, so a change to `api.py` or the reranker
  does not re-download it;
- a registry build cache for that image, the tag `rag:buildcache` in the same
  repository (`cacheFrom`/`cacheTo`, `mode: max`, OCI image manifest as Artifact
  Registry requires). It lets a CI runner, which has no local layer cache, reuse the
  dependency and model layers. It is best-effort: with no cache tag yet, or if the
  export fails (`ignoreError`), the build runs in full as before, so a laptop
  `pulumi up` is unaffected. The provider builds with a `docker-container` buildx
  builder (it creates one when only the default `docker` driver exists), which is
  what allows cache export;
- the service account `antagonist-ingest-run` with no project roles;
- the Cloud Run job `antagonist-ingest` (2 vCPU, 8 GiB, one-hour timeout).

`pulumi up` does not run the job. The GitHub Actions deploy runs it only when the
index inputs changed (see "Continuous deployment" in the root README); to run it
yourself use `eval "$(pulumi stack output ingestCommand)"` below, or start the
workflow manually with `ingest` set to true.

## Prerequisites

- Node.js 20+ and the Pulumi CLI, logged in to Pulumi Cloud (organization
  `pamelafahimhlaing-gmail-com-org` for the shared stacks).
- Docker with buildx, running, for the RAG image build.
- `gcloud auth application-default login` and
  `gcloud auth application-default set-quota-project <project-id>`, with permission
  to manage project services, Compute Engine networks, firewalls, disks and
  instances, Cloud Run, Artifact Registry, IAM service accounts and project IAM.

## Deploy and ingest

```sh
npm ci
pulumi stack init pamelafahimhlaing-gmail-com-org/dev
pulumi up

# Build the index (idempotent: a complete index is reused, a partial one resumes)
eval "$(pulumi stack output ingestCommand)"
```

Then deploy the [RAG stack](../../rag_api/pulumi/README.md) with this data stack
and configure the API's `ragStack`. That is the implemented retrieval path.
Optionally connect the API directly to the VPC (from `services/api/pulumi`):

```sh
pulumi config set dataStack pamelafahimhlaing-gmail-com-org/antagonist-data/dev
pulumi up
```

The ingest logs are in Cloud Logging under the job's executions
(`ingest_started`, `ingest_progress`, `ingest_completed`, or `ingest_reused`).
These snippets use Bash; `eval` is not a PowerShell command. In PowerShell,
inspect `pulumi stack output ingestCommand` and run the printed
`gcloud run jobs execute ... --wait` command directly.

## Configuration

| Key | Default | Purpose |
| --- | --- | --- |
| `gcp:project` | (required) | Google Cloud project |
| `gcp:region` | `us-central1` | Region for every resource; the API service must be in the same region |
| `zone` | `<region>-a` | VM and disk zone |
| `networkName` | `antagonist-data` | VPC name |
| `subnetCidr` | `10.20.0.0/24` | Subnet range, shared by the VM and Cloud Run instances |
| `chromaInternalIp` | `10.20.0.10` | Static internal address of the VM; must be inside `subnetCidr` |
| `chromaTag` | `chroma-server` | Network tag on the VM |
| `chromaClientTag` | `chroma-client` | Network tag a workload needs to reach Chroma |
| `allowIapSsh` | `false` | Allow SSH to the VM through IAP only |
| `chromaImage` | `chromadb/chroma:1.5.9` | Keep in step with compose.yaml and `chromadb` in services/rag_api/pyproject.toml |
| `machineType` | `e2-micro` | VM size; `e2-small` if Chroma needs more than 1 GB of memory |
| `diskType` | `pd-standard` | Boot and data disk type |
| `diskSizeGb` | `10` | Data disk size; the boot disk is a fixed 10 GB |
| `repositoryId` | `antagonist-data` | Artifact Registry repository for the RAG image |
| `ingestJobName` | `antagonist-ingest` | Cloud Run job name |
| `ingestCpu`, `ingestMemory` | `2`, `8Gi` | Job resources; 4Gi ran out when the downloaded model files also sat in the in-memory filesystem. The files are now in the image and only the float32 weights count, so less may do; measure first |
| `ingestTimeout` | `3600s` | Task timeout |
| `logLevel` | `INFO` | Job log level |

## Cost

With the defaults the VM and both disks (20 GB of `pd-standard`) fit Compute
Engine's free tier, which covers one `e2-micro` VM and 30 GB of standard disk per
billing account in us-central1, us-west1 or us-east1. If the billing account
already runs an `e2-micro`, expect about $7 a month at list price. The ingest job is
billed per run (a few cents) and usually falls within Cloud Run's free tier.
Artifact Registry storage is a few cents a month, growing with each RAG image
rebuild.

`e2-micro` has 1 GB of memory and a shared fraction of two vCPUs. If Chroma is
killed for memory (`sudo journalctl -u chroma`, or OOM entries in the VM's serial
console log), set `machineType` to `e2-small` (about $12 a month).

## Operations

- Chroma's data lives on the disk `chroma-data`. Changing the VM's startup
  configuration (for example `chromaImage`) replaces the VM; the disk and address
  are reattached. If the disk is lost, rerun the ingest job to rebuild the index.
- Not yet verified on a live VM: that Chroma comes back after a VM reboot.
  Container-Optimized OS keeps `/etc` stateless, so the systemd unit relies on
  cloud-init rewriting and starting it on each boot. Check once with
  `gcloud compute instances reset chroma --zone <zone>`, then rerun the ingest job
  (it should log `ingest_reused`).
- With `allowIapSsh` on: `gcloud compute ssh chroma --zone <zone> --tunnel-through-iap`,
  then `sudo journalctl -u chroma` or `docker logs chroma`.
- `pulumi destroy` deletes the VM, its data disk and the job. The index can be
  rebuilt from the pinned catalog.
