# Reranker Vertex AI

See the [retraining and promotion policy](RETRAINING.md) for data checks,
loss validation, matched evaluation, Vertex registration and GKE synchronization.

**December 12 baseline.** Full Vertex job `3405441017371951104` succeeded on
December 11 and published a confirmed release. Both Cloud Run and GKE loaded
`cross-encoder-c870529a20a52977` at the December 12 baseline inspection.
That release required positive MRR@5 gain. The [current release gate](#release-gate-and-rag-releases)
requires at least 0.02 gain and 0.90 top-1 accuracy for each configuration,
plus a comparison against the confirmed model on the same development queries.
See [MS5 automation](../../../infra/runbooks/ms5-release-automation.md) for
code and data triggers, GKE synchronization and recovery. The dated runs below
measure performance on development data only.

**Status: completed on Vertex AI · run by Pam · pipeline job `3861054446666514432`, November 12, 2026 (UTC).**
All six training runs and the comparison succeeded. Every run is logged in W&B.

**December 1, 2026: release automation added, not yet run in the cloud.** The pipeline
now ends with an MRR@5 [gate](#release-gate-and-rag-releases) and, for full runs that
pass it, a publish step that exports the best run to a releases bucket and starts
a new RAG Cloud Run revision, which loads it without an image rebuild (opt-in per
stack). Job `3861054446666514432` ran before these steps existed, so nothing has
been published yet. The `dev` stack's configuration now enables the Cloud
Scheduler trigger for a full run at 06:00 UTC on the 1st of every month; it takes
effect at the next `pulumi up` of this stack ([Monthly schedule](#monthly-schedule)).

**December 2, 2026: dev stack deployed (Pulumi update 4).** The releases bucket
`gs://the-antagonist-513806-reranker-releases` exists, both training images were
rebuilt, and the Cloud Scheduler job is enabled; its first run is due January 1,
2027 at 06:00 UTC. A one-off Vertex custom job (`2882367335623032832`) running as
the pipeline's service account got an ID token from the metadata server
(`id_token_ok True 786`), so the publish step can call `/ready`. Later that day
the RAG service was pinned to an image with the release loader and given the
releases bucket, `ragStack` was set so publish rolls the RAG service onto each
release, and the RAG service was switched to `rerankerMode: active` at the
operator's request (see the comment in `services/rag_api/pulumi/Pulumi.dev.yaml`).
A manual full run was started to test the path end to end.

Slides: [reranker-vertex-ai.pptx](reranker-vertex-ai.pptx) (3 slides with speaker notes).

## Question

Does training the production reranker recipe for **6 epochs instead of 3**
change ranking quality? Is the answer the same on **CPU and on a T4 GPU**? How
much of any difference is run-to-run noise?

This is also the MS3 "advanced training workflows" deliverable:

| Rubric item | Where it is met |
|---|---|
| Experiment tracking with W&B | Every run logs config, curves, metrics and an artifact to W&B project `reranker-vertex-ai` ([W&B tracking](#wb-experiment-tracking)); the data is exported into [evidence/wandb](evidence/wandb/3861054446666514432/) |
| Serverless training on Vertex AI, at least one run logged and reproducible | Six runs in one Vertex AI pipeline job, deployed with Pulumi, pinned by image digest, lock, data hash and seed ([reproduce](#1-reproduce-the-training-runs)) |
| Multi-GPU or distributed training, if applicable | **Not applicable.** One T4 trains this ~23M-parameter MiniLM cross-encoder in 1.5–2.6 minutes. Splitting it across GPUs would add start-up and synchronization overhead without a useful speed-up |

## Results

Pipeline job `3861054446666514432` ran from 01:15 to 03:00 UTC on November 12, 2026.
All six runs use the same 762 evaluation queries, and every run starts from the same untrained score:
- top-1 accuracy 0.8543;
- MRR@5 0.8815.

| Run | Hardware | Epochs | Training time | Top-1 after | MRR@5 after | W&B |
|---|---|---|---|---|---|---|
| `cpu-3ep` | 8 vCPU | 3 | 47.0 min | 0.9121 | 0.9140 | [wynjvdyx](https://forge.coreweave.com/wandb/pamelafahim-hlaing/reranker-vertex-ai/runs/wynjvdyx) |
| `cpu-6ep` | 8 vCPU | 6 | 94.3 min | 0.9160 | 0.9160 | [q359fliz](https://forge.coreweave.com/wandb/pamelafahim-hlaing/reranker-vertex-ai/runs/q359fliz) |
| `cpu-3ep-repeat` | 8 vCPU | 3 | 52.1 min | 0.9121 | 0.9140 | [u8z1g63r](https://forge.coreweave.com/wandb/pamelafahim-hlaing/reranker-vertex-ai/runs/u8z1g63r) |
| `gpu-3ep` | 1× T4 | 3 | 1.6 min | 0.9108 | 0.9134 | [geiphc5s](https://forge.coreweave.com/wandb/pamelafahim-hlaing/reranker-vertex-ai/runs/geiphc5s) |
| `gpu-6ep` | 1× T4 | 6 | 2.6 min | 0.9160 | 0.9160 | [n4e8tw5u](https://forge.coreweave.com/wandb/pamelafahim-hlaing/reranker-vertex-ai/runs/n4e8tw5u) |
| `gpu-3ep-repeat` | 1× T4 | 3 | 1.5 min | 0.9108 | 0.9134 | [d9f32kd0](https://forge.coreweave.com/wandb/pamelafahim-hlaing/reranker-vertex-ai/runs/d9f32kd0) |

The full report, with weight hashes and per-query changes, is
[comparison.md](evidence/vertex/3861054446666514432/comparison.md). What the results show:

- **Training helps.** Top-1 rises from 85.4% to 91.1–91.6% in every run.
- **Noise.** Each repeat ranks all 762 queries exactly as its original (0/762 top-1
  changes) on both devices. The trained weights are not byte-identical, however:
  - on GPU, because fp16 arithmetic is not exact;
  - on CPU, the full-length runs differ too, although the short smoke-run pair
    matched; the training loss is identical (0.3459).

  So the claim is "same results", not "same weights".
- **6 vs 3 epochs.** CPU fixes 3 queries and GPU fixes 4; none are broken. This is a
  small gain, larger than the observed noise.
- **Ceiling.** Hit@5 is 0.916 before and after training. The reranker only reorders
  the top 5 frozen MiniLM candidates, so 91.6% is the best top-1 it can reach. At
  6 epochs it reaches that ceiling on both devices, so better candidates would help
  more than more epochs.
- **CPU vs T4.** At 6 epochs the scores are identical. At 3 epochs the T4 gets 1
  query fewer right (694 vs 695 of 762). The T4 trains about 29× faster at
  3 epochs and 36× faster at 6.

  Each GPU task still took about 8 minutes end to end, because Vertex has to start
  the machine and pull the large GPU image. The whole job took 1 h 45 min, set by the
  slowest run, `cpu-6ep`.

The metrics come from reused development rows, so read them as evidence, not as a
reason to change production (see [Limitations](#limitations)).

## W&B experiment tracking

Each training run logs four things to W&B:
- **Config:** the training signature (seed 42, epochs, learning rate, batch size,
  negatives, max length, data hash), device, GPU model, image digest, code hashes
  and packages.
- **Curves:** `train/loss`, `train/learning_rate`, `train/grad_norm` and
  `train/epoch` every 30 steps, streamed live from Vertex AI through the
  Hugging Face Trainer's `report_to=["wandb"]`.
- **Summary:** top-1, MRR@5, hit@5 and recall@5 before and after training, training
  time and the trained-weights SHA-256.
- **Artifact:** `run-<id>`, containing `manifest.json`, `evaluation.json`,
  `evaluation.predictions.jsonl` and `crossencoder/training.json`. The weights
  themselves stay in the bucket.

Runs are tagged `full`/`smoke`, `cpu`/`cuda` and `epochs-N`. W&B's **group** is the
Vertex pipeline job ID, which is also the run directory in the bucket. One job's
runs therefore sit together in W&B and line up one-to-one with its outputs. Each
run's `manifest.json` stores its W&B entity, project, run ID and URL.

How the API key flows, without ever being logged:
1. Pulumi holds it as an encrypted stack secret (`wandbApiKey`).
2. Pulumi copies it into Secret Manager as `reranker-vertex-ai-wandb-api-key`.
3. Only the pipeline service account can read it. The `train` step reads it at
   start-up via the metadata server, and the step's JSON logs redact it.

Repository copies of the W&B record:

| Path | Contents |
|---|---|
| [evidence/wandb/3861054446666514432/runs.json](evidence/wandb/3861054446666514432/runs.json) | Per run: name, ID, URL, group, tags, key config, full summary |
| [evidence/wandb/3861054446666514432/history.csv](evidence/wandb/3861054446666514432/history.csv) | Every logged training step: loss, learning rate, gradient norm, epoch |
| [docs evidence record](../../../docs/milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md): [gpu-3ep](../../../docs/milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/wandb-gpu-3ep-charts.png), [gpu-6ep](../../../docs/milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/wandb-gpu-6ep-charts.png), [gpu-3ep-repeat](../../../docs/milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/wandb-gpu-3ep-repeat-charts.png) | W&B dashboard screenshots |
| [evidence/vertex/3861054446666514432/](evidence/vertex/3861054446666514432/) | `comparison.json`/`.md` from the pipeline, and `pipeline-job.json` (task states, times, machine specs and images, read from the Vertex AI API) |

[`export_wandb.py`](export_wandb.py) regenerates the W&B files. It runs in the CPU
image, which already has `wandb`, and takes the key from Secret Manager:

```bash
cd experiments/pam/reranker-vertex-ai
export WANDB_API_KEY="$(gcloud secrets versions access latest --secret=reranker-vertex-ai-wandb-api-key --project the-antagonist-513806)"
MSYS_NO_PATHCONV=1 docker run --rm -e WANDB_API_KEY --mount "type=bind,source=$(pwd -W),target=/work" \
  --entrypoint python reranker-vertex-ai-cpu /work/export_wandb.py --job <pipeline job ID>
```

It refuses to overwrite an existing export.

![W&B charts for gpu-6ep](../../../docs/milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/wandb-gpu-6ep-charts.png)

## 1. Reproduce the training runs

### Origin and what changed

[`train_reranker.py`](train_reranker.py) is a copy of
[Harel's trainer](../../harel/semantic-grounding-2026-10/train_reranker.py) at
commit `1e18617`. Harel's folder is unchanged.

The copy adds:
- `--epochs` (default 3, his recipe);
- `--device cpu|cuda`, which refuses to fall back to CPU silently;
- `--image`, recorded in the manifest;
- W&B logging;
- the dataset catalog check from Harel's trainer after `dc390b8`, which also
  accepts the reranker catalog fingerprint. Without it, training stopped with
  "Dataset catalog does not match the pinned catalog" once the stock/flow
  classification changed the full catalog fingerprint.

`train_crossencoder` is his function with two changes: an epoch count and
`report_to=["wandb"]`. Everything else is imported unchanged from his
[`retrieval.py`](../../harel/semantic-grounding-2026-10/retrieval.py):
- corpus;
- hard-negative mining;
- metrics;
- reranking.

The training data is his frozen `data/development.jsonl`, read in place and
hash-checked. His seed (42), learning rate (2e-5), batch size (16), warmup and loss
are kept.

[`pyproject.toml`](pyproject.toml) is his environment plus `wandb==0.31.0`. Torch
is split into `cpu` and `cu129` extras, so both images come from one
[`uv.lock`](uv.lock), and every one of his pins is kept. `cu129` covers both the
T4 (`sm_75`) and newer local GPUs.

### Vertex AI job configuration

The six runs are defined once, in
[`runs.py`](vertexpipeline/reranker_pipeline_steps/runs.py).
[`pipeline.py`](vertexpipeline/pipeline.py) compiles them into the KFP v2 spec
[`reranker_pipeline.yaml`](vertexpipeline/reranker_pipeline.yaml). That file is
generated: never edit it by hand. The wiring mirrors the
[ERE pipeline](../../../services/ere/vertexpipeline/pipeline.py).

| Task | Runs | Machine | Image |
|---|---|---|---|
| `guard` | first; every other task waits for it | 1 vCPU, 2 GB | CPU image |
| `check-data` | after the guard, before any training | 1 vCPU, 4 GB | CPU image |
| `train-cpu` ×3 | `cpu-3ep`, `cpu-6ep`, `cpu-3ep-repeat` | 8 vCPU, 16 GB | `reranker-cpu@sha256:c01cc1ee…` |
| `train-gpu` ×3 | `gpu-3ep`, `gpu-6ep`, `gpu-3ep-repeat` | 4 vCPU, 15 GB, 1× `NVIDIA_TESLA_T4` | `reranker-gpu@sha256:d849429c…` |
| `compare` | after all six | 1 vCPU, 2 GB | CPU image |
| `gate` | after `compare`, with production replay | 4 vCPU, 12 GB | CPU image |
| `publish` | after `gate`, only when its decision is `publish` | 1 vCPU, 2 GB | CPU image |

Pipeline job settings:
- **Parameters:** `runs_root` (the bucket's `runs/`), `wandb_secret` (the Secret
  Manager version), `run_kind` (`smoke` = 4 queries per run, `full`), and for the
  release steps `releases_root` (the releases bucket), `min_mrr_gain` (default 0.02),
  `rag_service` (`projects/P/locations/R/services/S`) and `rag_url` (its origin);
  both empty = publish only.
- **Service account:** `reranker-training@<project>`, with only these grants:
  - Vertex AI User;
  - Logs Writer;
  - object admin on the runs bucket and on the releases bucket;
  - reader on the image repository;
  - accessor on the W&B secret;
  - `actAs` on itself;
  - with `ragStack` set, on the RAG service only: Cloud Run Developer (to change
    its template label) and Invoker (to read `/ready`), plus Service Account User
    on the RAG runtime account, which Cloud Run requires to update a service
    that runs as it, and Artifact Registry Reader on the repository that holds
    the RAG image (taken from the RAG stack's `image` output), because Cloud Run
    checks that whoever deploys a revision can pull its image. Developer lets
    this account change the RAG service's settings, not only restart it.
    The first full run, on Dec 2, 2026 (job `765517997128286208`), failed to
    publish without that reader grant (HTTP 403 on the PATCH); the pointer
    was removed and v1 kept serving. After the grant was applied, the same
    publish step was resubmitted on its own as Vertex custom job
    `7739160884160757760` (same image, account and arguments, reusing that
    job's passed gate and export). It confirmed `cross-encoder-c870529a20a52977`
    (candidate `cpu-6ep`, MRR@5 0.8807 to 0.9160) on revision
    `antagonist-rag-00014-fx7`; `/ready` reports `source: release`.
- **Caching:** off, so every submission trains again.
- **Outputs:** written through Cloud Storage FUSE.

The exact submitted job, including images and machine specs, is recorded in
[pipeline-job.json](evidence/vertex/3861054446666514432/pipeline-job.json).

[`pulumi/`](pulumi/) is stack `reranker-vertex-ai`, mirroring
[`services/ere/pulumi`](../../../services/ere/pulumi/README.md). It creates:
- the APIs;
- an Artifact Registry repository;
- both training images, built for `linux/amd64` and pinned by digest;
- a private versioned bucket;
- the service account and its role bindings;
- the W&B secret;
- the uploaded pipeline spec, with the image digests substituted in;
- a Cloud Scheduler job that submits `pipelineJobs.create` with the runtime
  parameters (including `rag_service` and `rag_url` from `ragStack`, if set). Its
  cron is `schedule` (default `0 6 1 * *`: 06:00 UTC on the 1st of every month)
  in `timeZone`. It is paused unless the stack sets `paused: false`; the
  committed `dev` stack does, so dev runs monthly (see [Monthly schedule](#monthly-schedule));
- a private, versioned releases bucket (`<project>-reranker-releases`, output
  `releasesRoot`) that the RAG service reads.

### What pins a run

| Pin | How |
|---|---|
| Code and environment | The image digest is recorded in the manifest and W&B. Images install from `uv.lock` with `--locked`; the manifest also records the lock hash and the SHA-256 of `train_reranker.py` and Harel's `retrieval.py` |
| Models | Both upstream models are pinned by revision and baked into the image (`cache_models.py`); runs use `--local-files-only` |
| Data | The frozen `development.jsonl` hash is checked before training |
| Randomness | Seed 42 |

To reproduce job `3861054446666514432`, submit the same spec with `runKind full`
(next section). Expect the same scores. Expect different weight bytes, as the noise
pairs above showed.

## 2. Run the ML pipeline

### Prerequisites

Before you start:
- `gcloud auth application-default login`
- Pulumi CLI, Node.js 20+, and Docker with buildx.
- **T4 quota:** "Custom model training Nvidia T4 GPUs" in `us-central1` must be at
  least 3, one per parallel GPU run. On November 11 it was 0; it was raised to 3.
  In the console the service is listed as **Agent Platform API**: filter by
  `custom_model_training_nvidia_t4_gpus`.
- **A W&B account and API key** (wandb.ai → User settings → API keys).

### Deploy and run

All commands are run from the repository root in Git Bash.

```bash
cd experiments/pam/reranker-vertex-ai/pulumi
npm ci
pulumi stack select dev                     # or: pulumi stack init dev && pulumi config set gcp:project <project>
pulumi config set --secret wandbApiKey      # prompts; paste the key
pulumi config set runKind smoke             # smoke first: all six runs + compare on 4 queries each
pulumi up                                   # builds and pushes both images (the GPU image is ~13 GB unpacked)
eval "$(pulumi stack output runCommand)"    # runs the scheduler job once now (see below)
pulumi config set runKind full && pulumi up # then the full comparison
eval "$(pulumi stack output runCommand)"
```

`runCommand` for a paused job resumes it, runs it once and pauses it again (Cloud
Scheduler refuses to run a paused job). For an active job it only runs it, so an
on-demand run never switches the monthly schedule off.

#### Monthly schedule

The `dev` stack sets `paused: false` and `runKind: full`, so after `pulumi up`
Cloud Scheduler submits a full pipeline job at 06:00 UTC on the 1st of every
month (output `schedule`). The [data check](RETRAINING.md) can skip the six
training runs. Eligible jobs train all six configurations, compare the winner
with the confirmed release and publish only approved changes. Vertex names each job, so runs never share a directory,
and the [guard](#one-job-at-a-time) stops a run that starts while another is
still active. Scheduler
retries are off (a retried POST would start a duplicate run).

```bash
pulumi config set schedule "0 6 1 * *"      # default; any cron in timeZone (default Etc/UTC)
pulumi config set paused true && pulumi up  # stop the monthly runs; runCommand still works
pulumi stack output schedule                # "0 6 1 * * Etc/UTC" or "paused (on demand only)"
```

The schedule is managed by this Pulumi stack. The MS5 `Train and publish
reranker` workflow now deploys it after relevant main changes; the existing monthly
Scheduler trigger remains enabled. Manual `pulumi up` remains available.

#### One job at a time

[`guard.py`](vertexpipeline/reranker_pipeline_steps/guard.py) is the pipeline's
first task; the six training runs wait for it. It reads its own job through the
Vertex AI API for the pipeline name and create time, lists the project's jobs of
that pipeline in the region (`pipeline_name` filter), and fails with
`pipeline_already_running` (ERROR) when another job that has not succeeded,
failed or been cancelled was created earlier; equal create times go to the lower
job ID. So of any overlapping jobs, from the schedule, `runCommand` or a manual
submission, only the oldest trains and publishes. A blocked job costs one small
CPU task, but every Vertex task starts with machine setup and an image pull: a
one-off custom job on the CPU training image took about 9.5 minutes end to end
for about 3 seconds of work (December 2, 2026). The guard therefore also adds
several minutes before every run's training starts.
- Every job exists in Vertex before its first task runs, so of two jobs started
  together the later one always sees the earlier one; they cannot both stop or
  both continue.
- There is no lock to release. A crashed or cancelled job stops counting once
  Vertex marks it finished. A job stuck in a non-final state blocks later runs
  until it is cancelled; each blocked run names it in its error.
- It fails closed: if the job list cannot be read after three attempts (403,
  repeated 5xx or network errors), the step fails with `guard_unavailable` and
  nothing trains.
- The pipeline account's Vertex AI User role includes listing and reading
  pipeline jobs; no grant was added. The filter and resource-name placeholder
  were unverified at the December 2 checkpoint; the December 11 full job
  `3405441017371951104` subsequently completed the guard and publication.

```bash
gcloud logging read 'jsonPayload.service="reranker-pipeline" AND jsonPayload.error_code="pipeline_already_running"' --project <project> --limit 10
```

Each `runCommand` or scheduled run creates a new Vertex pipeline job. To follow it:
- **Vertex AI → Pipelines** in the console, for the graph and step logs;
- **W&B → project `reranker-vertex-ai`**, for live curves (group = job ID);
- Cloud Logging, for the steps' JSON events:
  ```bash
  gcloud logging read 'jsonPayload.service="reranker-pipeline"' --project <project> --limit 20
  ```

The full run takes about 1 h 45 min. The T4 runs finish in about 8 minutes; the
CPU runs take the rest.

### Outputs

```text
gs://<project>-reranker-vertex-ai/runs/<pipeline job>/<run>/
    manifest.json                     # status, hashes (code, lock, data, weights), image digest, W&B ids
    evaluation.json                   # top-1, MRR@5, hit@5, recall@5 before/after training
    evaluation.predictions.jsonl
    training_negatives.jsonl
    crossencoder/{training.json,model/}
gs://<project>-reranker-vertex-ai/runs/<pipeline job>/comparison/{comparison.json,comparison.md}
gs://<project>-reranker-vertex-ai/runs/<pipeline job>/gate/gate.json            # per-run MRR@5 gain, candidate, decision
gs://<project>-reranker-releases/cross-encoder-<16 hex>/                      # RAG-format export: 7 model files + manifest.json
gs://<project>-reranker-releases/published/<pipeline job>.json                  # what that job published
gs://<project>-reranker-releases/current.json                                   # the release the RAG service loads
```

### Release gate and RAG releases

[`gate.py`](vertexpipeline/reranker_pipeline_steps/gate.py) runs after `compare`:
- **Blocks** a full release if any run gains less than 0.02 MRR@5 by default,
  scores below 0.90 top-1 accuracy, or the winner regresses on either metric
  in a [matched production comparison](RETRAINING.md). Invalid metrics stop the step.
- **Passes** otherwise. The candidate is the run with the highest MRR@5 after
  training; ties go to the first run in [`runs.py`](vertexpipeline/reranker_pipeline_steps/runs.py),
  so CPU runs are preferred. Full runs get decision `publish`.
- **Smoke runs never publish.** They train and evaluate on four queries, so a run
  whose queries are already ranked first cannot gain. The gate records the gains,
  logs `gate_smoke_below_threshold` at WARNING for runs at or below the
  threshold, and writes `skip_smoke`; smoke runs never publish.

To find failed gates:

```bash
gcloud logging read 'jsonPayload.service="reranker-pipeline" AND (jsonPayload.error_code="quality_threshold_failed" OR jsonPayload.error_code="production_regression")' --project <project> --limit 10
```

[`publish.py`](vertexpipeline/reranker_pipeline_steps/publish.py) then:
1. checks the candidate's `model.safetensors` against the SHA-256 in its manifest
   and in `gate.json`;
2. exports it with [`export_reranker.export`](../../../ml/src/antagonist_ml/training/export_reranker.py),
   the exporter behind the approved `series-reranker-v1`. It refuses runs whose
   catalog, document version or embedding revision do not match the current
   retrieval policy (error code `export_refused`) and writes the manifest the RAG
   service validates;
3. registers the approved manifest as a Vertex reference version. If it matches
   the confirmed model, it preserves the pointer and skips the rollout.
4. For a changed release, writes `published/<job>.json` with `status: pending`, then `current.json`
   last, and updates the record's `status` with the outcome: `published` (no RAG
   service), `confirmed`, `rejected`, `revision_failed`, `revision_unknown` or
   `unconfirmed`. Only `published` and `confirmed` records are rollback targets;
5. rolls the RAG service onto the release (when `rag_service` is set), described next.

`current.json` is `{"schema": 1, "model_version", "manifest_sha256", "prefix",
"files", "pipeline_job", "candidate", "mrr_at_5_before", "mrr_at_5_after",
"published_at"}`. Exports are immutable: publishing the same weights again reuses
the existing `<model_version>/` only if its files match its manifest.

**How the RAG service picks it up: a new Cloud Run revision.** Every RAG instance
loads `current.json` once when it starts. The publish step therefore starts a new
revision:
1. It reads the RAG service through the Cloud Run Admin API v2, sets the template
   label `reranker-publish` to the pipeline job name and writes the service back
   with its `etag` (a concurrent change, such as a `pulumi up`, makes this fail
   instead of being overwritten). A template change creates a revision.
2. Cloud Run starts it; its instances load the release before they pass the
   startup probe (retrying transient Cloud Storage errors a few times). Traffic
   moves only then, and requests already running on the old revision finish. All
   instances change, including the `minInstances` warm one. The step polls the
   service until the new revision is the latest ready one (up to 15 minutes); a
   429, 5xx or network error on one poll is retried.
3. **Verification:** it reads `GET <rag_url>/ready` with an ID token (fetched on
   each attempt). `/ready` reports `reranker.release.revision`, the Cloud Run
   revision (`K_REVISION`) whose startup check produced the answer. Only the new
   revision's answer counts: an old instance's answer, a 503 or a token error is
   asked again, up to 6 times.

Outcomes:
- **Confirmed:** the new revision reports the published `manifest_sha256`:
  `rag_release_confirmed`, with the revision name.
- **Revision failed:** the label write was refused (for example a 409 from a
  concurrent `pulumi up`) or Cloud Run reports the new revision failed. The old
  revision keeps serving the previous release, so the step restores the previous
  `current.json`, logs `rag_revision_not_ready` and fails with `rag_revision_failed`.
- **Revision state unknown:** no ready revision after 15 minutes
  (`rag_revision_timeout`) or the API refused a poll (`rag_revision_unknown`).
  The revision may still come up, and its instances have already read the new
  `current.json`, so the step keeps it and fails. Check the revision in the
  console before acting.
- **Rejected:** the new revision reports that the release itself is unusable
  (`invalid_pointer`, `manifest_hash_mismatch`, `artifact_rejected`,
  `pointer_mismatch` or `release_too_large`) and fell back to the image's model.
  The step restores the previous `current.json`, starts one more revision (label
  `<job>-restore`) so instances reload the previous release, logs
  `rag_release_rejected` at ERROR and fails. For a first release there is nothing
  to restore: `current.json` is removed and no extra revision is started.
- **Unconfirmed:** after 6 attempts the new revision has not reported the release
  (a transient load error such as `network_error`, `/ready` unavailable, or only
  old instances answering), or `/ready` answered 401/403/404: the step fails with
  `rag_verify_failed` and keeps `current.json`, which the next instance start loads.

`current.json` is read and written through the FUSE mount with no generation
precondition. Two publish steps cannot overlap because of the
[one-job-at-a-time guard](#one-job-at-a-time).

**Pulumi drift.** The RAG stack ignores changes to the `reranker-publish` label
(`ignoreChanges`), so `pulumi refresh`/`preview` do not plan to remove it. A later
Pulumi update of the service's template starts another revision; it loads the
same `current.json`, so it cannot roll the model back.

To turn it on, in this order:
1. Here: `pulumi up` without `ragStack`, which creates the releases bucket.
2. In `services/rag_api/pulumi/Pulumi.dev.yaml`, add
   `antagonist-rag:rerankerReleaseUri: <this stack's releasesRoot>` and commit it;
   CI deploys the RAG stack from the committed file, and that deploy grants the
   RAG runtime account read access to the bucket, so the bucket must exist
   first. The RAG image must contain the release loader (built from code at or
   after this change); an older pinned `imageDigest` ignores the setting.
3. Here: `pulumi config set ragStack <organization>/antagonist-rag/dev` and `pulumi up`.
   This adds the grants above and passes `rag_service` and `rag_url` to the
   pipeline (output `ragService`).

The publish step's `/ready` check needs an ID token from the metadata server's
`identity` endpoint. Google's documentation lists it for Compute Engine, App
Engine, Cloud Run, GKE and Cloud Build, not Vertex AI custom jobs, so it was
checked in this project on December 2, 2026 with a one-off custom job as the
pipeline's service account: it returned a token. Without one, every rollout
would end `rag_verify_failed` (the release still loads; only the confirmation fails).

`rerankerMode` (`shadow` or `active`) still decides whether the model's order is applied.

**Roll back** in two steps. Running instances read `current.json` only at
startup, so changing it alone affects only later cold starts.
1. Restore an earlier pointer from a record whose `status` is `confirmed` or
   `published` (the bucket is also versioned):
   `gcloud storage cp gs://<bucket>/published/<earlier job>.json gs://<bucket>/current.json`.
2. Start a new RAG revision so every instance reloads it, for example
   `gcloud run services update <rag service> --region <region> --project <project> --update-labels reranker-publish=rollback-$(date +%Y%m%d%H%M)`.
   This command has not been run here; confirm a new revision appears
   (`gcloud run revisions list --service <rag service> ...`). gcloud may also set
   the label on the service itself, which the next RAG `pulumi up` removes
   (harmless: that update loads the same `current.json`). Alternatively, change
   any template setting through Pulumi.

**What the gate means.** It uses the same development rows and frozen MiniLM
candidates as the comparison (see [Limitations](#limitations)). It stops training
runs that clearly failed. It is not held-out evidence that a new model beats the
current reranker, and this path skips the image rebuild and parity steps of the
[manual release runbook](../../../infra/runbooks/discussion-cloud-handoff.md).
With `rerankerMode=active`, a release that passes the gate changes live rankings.

### GPU driver note

Vertex AI mounts the host NVIDIA driver at `/usr/local/nvidia/lib64` but does not
put it on the loader path. NVIDIA's CUDA base images set that path; `python:3.13-slim`
does not. Without it, torch reports no CUDA, and the trainer stops rather than
silently training on CPU. That is what failed the first smoke run,
`7845614216982560768`. The [Dockerfile](Dockerfile) sets
`LD_LIBRARY_PATH=/usr/local/nvidia/lib64`. After that fix, smoke run
`1582514510193754112` passed all seven tasks.

### Local tests and smoke runs

```bash
docker build --target tests -f experiments/pam/reranker-vertex-ai/Dockerfile -t reranker-vertex-ai-tests .
docker run --rm --network none reranker-vertex-ai-tests

docker build --target runtime -f experiments/pam/reranker-vertex-ai/Dockerfile -t reranker-vertex-ai-cpu .
docker build --target runtime --build-arg TORCH=cu129 -f experiments/pam/reranker-vertex-ai/Dockerfile -t reranker-vertex-ai-gpu .
mkdir -p artifacts/training-runs/reranker-vertex-ai-local
docker run --rm --network none -e WANDB_MODE=offline \
  --mount "type=bind,source=$(pwd -W)/artifacts/training-runs/reranker-vertex-ai-local,target=/outputs" \
  reranker-vertex-ai-cpu --output /outputs/smoke-cpu-3ep --epochs 3 --smoke --local-files-only
# GPU: use the -gpu image, add --gpus all and --device cuda.
```

To recompile the pipeline after changing `runs.py` or `pipeline.py`, reuse ERE's
uv project, which pins `kfp==2.18.0`:

```bash
uv run --project services/ere/vertexpipeline --locked python experiments/pam/reranker-vertex-ai/vertexpipeline/pipeline.py
uv run --project services/ere/vertexpipeline --locked python experiments/pam/reranker-vertex-ai/vertexpipeline/pipeline.py --check
```

## 3. Deploy the service

This stack publishes reranker releases (see
[Release gate and RAG releases](#release-gate-and-rag-releases)); it deploys no
service. The RAG service loads them only when its
[stack](../../../services/rag_api/pulumi/README.md) sets `rerankerReleaseUri`, and
is rolled onto each release only when this stack sets `ragStack`.

The live application runs on Cloud Run and Firebase Hosting. It is deployed from
the Pulumi `dev` stacks in this order:
1. [data](../../../services/data/pulumi/README.md): Chroma VM, VPC and the ingest
   Cloud Run job.
2. [RAG](../../../services/rag_api/pulumi/README.md): private Cloud Run service.
3. [ERE](../../../services/ere/pulumi/README.md): its Vertex pipeline, then the
   private Cloud Run service with `bundleRun`.
4. [auth](../../../services/auth/pulumi/README.md): Firebase sign-in and allowlist.
5. [API](../../../services/api/pulumi/README.md): public Cloud Run service; the
   sign-in check is enforced by the API.
6. [web](../../../apps/pulumi/README.md): Firebase Hosting.

Each stack follows the same pattern:

```bash
cd services/api/pulumi        # or the stack's directory
npm install
pulumi stack select dev
pulumi config set gcp:project <project-id> && pulumi config set gcp:region us-central1
pulumi config set --secret <key> <value>   # per stack, e.g. fredApiKey and jevApiKey for the API
pulumi up                                  # builds the image, pushes it by digest, rolls out a revision
pulumi stack output url
```

Each stack README lists its configuration keys and stack references. For the API,
these are `ragStack`, `ereStack`, `dataStack` and `authStack`. The deployed
revisions and image digests checked on November 11 are in the
[cloud deployment evidence](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md).

## 4. Access the API

Base URL: `https://antagonist-api-dha4u3j3ja-uc.a.run.app` (`pulumi stack output url`
in `services/api/pulumi`). Every route except `/api/v1/health` needs a Firebase ID
token from an allowlisted Google account.

| Endpoint | Purpose |
|---|---|
| `GET /api/v1/health` | Liveness check; no external calls and no token needed |
| `GET /api/v1/ready` | Runs a small live Jev/RAG/FRED example; returns 503 until it works |
| `POST /api/v1/analyze` | Analyzes one person's argument (`text`, `input_type: single_claim`, optional `reference_date`, `time_zone`); returns contract 0.10.0 |
| `GET /api/v1/examples` | Lists the catalog series and template examples |

Get a token with `node token-helper.js` in `services/auth/pulumi`. It opens a local
Google sign-in page and shows the token. Then:

```bash
API_URL=https://antagonist-api-dha4u3j3ja-uc.a.run.app
curl "$API_URL/api/v1/health"                                  # {"status":"ok"}
curl -H "Authorization: Bearer $API_TOKEN" "$API_URL/api/v1/ready"
curl -X POST "$API_URL/api/v1/analyze" \
  -H "Authorization: Bearer $API_TOKEN" -H "Content-Type: application/json" \
  -d '{"text":"The U.S. unemployment rate increased from May 2024 to June 2024.","input_type":"single_claim"}'
```

On November 11 the analyze call returned **SUPPORTED**: UNRATE went from 3.9 to 4.1.
The full request and response are in
[analyze-response.json](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/analyze-response.json).
Field-level documentation is in the [API README](../../../services/api/README.md).

## Layout

| Path | Role |
|---|---|
| [`train_reranker.py`](train_reranker.py) | Training script (see [Origin](#origin-and-what-changed)) |
| [`cache_models.py`](cache_models.py) | Bakes both pinned upstream models into the image |
| [`export_wandb.py`](export_wandb.py) | Copies a job's W&B runs and training history into `evidence/wandb/` |
| [`Dockerfile`](Dockerfile) | Targets `runtime` (build arg `TORCH=cpu` or `cu129`) and `tests`; build context is the repository root |
| [`tests/`](tests/) | Harel's three training-boundary tests run against this copy, plus argument checks |
| [`vertexpipeline/`](vertexpipeline/) | KFP pipeline, step code (`train`, `compare`, `gate`, `publish`, `runs`, `common`) and its offline tests |
| [`pulumi/`](pulumi/) | Stack `reranker-vertex-ai` |
| [`evidence/`](evidence/) | W&B export and screenshots, Vertex job record, comparison |
| [`reranker-vertex-ai.pptx`](reranker-vertex-ai.pptx) | Three-slide summary: process, W&B, results |

## Limitations

- Metrics come from reused development rows and frozen MiniLM candidates. They
  are not production RAG and not an independent benchmark. Harel's
  [training guide](../../harel/semantic-grounding-2026-10/TRAINING.md) has the
  same limits.
- Choosing 6 epochs because it scores higher here would be selecting on this
  evaluation set. A production change needs held-out confirmation. The ceiling
  result suggests better candidates would help more than more epochs.
- Smoke runs only check that everything runs; their metrics are not results.
- The [December 12 cloud run](../../../docs/milestones/ms5/evidence/release-2026-12-12/README.md#completed-code-triggered-training-and-publication)
  trained, evaluated and published the same weights. GKE verified the running
  model. Replacement with different weights was exercised offline.
- Cost: the full job used about 3.6 hours of 8-vCPU machines and 25 minutes of T4
  machines. The stack's standing costs are image storage in Artifact Registry and
  the bucket. `pulumi destroy` removes them, but only after the bucket is emptied,
  because it is not force-destroyed.
