# Release, training and model synchronization

The [submission evidence](../../docs/milestones/ms5/README.md) distinguishes recorded executions from workflow behavior. The [infrastructure map](../README.md) identifies the owner of each resource.

## Actual deployment

| Surface | Location / responsibility |
|---|---|
| Website | https://the-antagonist-513806.web.app; Firebase Hosting and Google sign-in |
| Browser API | https://antagonist-gke.endpoints.the-antagonist-513806.cloud.goog |
| Kubernetes | Project `the-antagonist-513806`, cluster `antagonist-gke`, `us-central1`, namespace `antagonist` |
| Workloads | API, shared Claim and Discussion worker, RAG and ERE deployments; persistent Chroma StatefulSet; ingest CronJob template |
| Scaling | API HPA 1-3 replicas; worker/ERE 1-2; RAG one replica |
| Claim and Discussion state | Dedicated `antagonist-gke-discussion` Firestore database, task queue and reconciliation job |
| Images/configuration | Existing Cloud Run services; GKE Pulumi reads their live immutable images and configuration |
| Cloud Run standby | RAG minimum instances is zero and the old API Discussion reconciler is paused; GKE's separate reconciler remains enabled |
| Model pointer | `gs://the-antagonist-513806-reranker-releases/current.json`; matching `published/<job>.json` must be confirmed |
| Monthly training | Existing full reranker pipeline on the first at 06:00 UTC; ERE Scheduler stays paused |

## Application release

1. Every push runs full Tests. Backend line coverage must reach 70%; shared code
   coverage cannot compensate for a lower backend result. Every PR also runs
   browser/proxy/API integration, including documentation-only PRs.
2. Existing path-filtered Cloud Run and Hosting workflows deploy only after a
   successful full Tests run for the current main SHA.
3. `Deploy GKE apps` starts on main pushes and compares the tested main commit
   with the last successful GKE release, including changes from intervening
   superseded commits. It derives required service workflows from their actual
   push-path filters and waits for exact-SHA runs. After CI passes, missing
   allowlisted service workflows are dispatched on current main. Queued runs are
   reused; failed/cancelled runs block deployment rather than being blindly retried.
   With no deployed ancestor in the recent successful history, all tracked inputs
   are reconciled. Only the dependency job has `actions: write`; it has no cloud
   identity permission. [GitHub supports workflow dispatch using GITHUB_TOKEN](https://docs.github.com/en/actions/concepts/security/github_token).
4. GKE Pulumi copies live images/configuration. Index-input changes select ingest.
   Post-deploy waits for API/worker/RAG/ERE rollouts and performs public
   auth/CORS/health and in-cluster readiness checks.

Manual recovery: dispatch `deploy-gke-apps.yml` on current tested main. Set
`ingest=true` when repairing the index. Both push and manual releases compare
against the last successful GKE release; index changes across that interval
select ingest automatically.
Smoke checks reject unauthenticated access but do not replace signed-in checks.

After the workflow finishes, check an authenticated Scheduler attempt in the new worker’s logs. Compare the external health response with backend connectivity during the change. The built-in smoke checks retry transient errors. Success does not establish an interruption-free transition. See [gateway triage](gke-alerts.md).

## Training and publication

Relevant changes under the reranker package, frozen data/retrieval inputs,
ML/contracts, catalog/chunking or RAG preprocessing trigger `Train and publish
reranker` on main. Documentation, evidence and tests alone do not spend training
compute. Workflow-only edits run CI without starting training; manual dispatch
can exercise orchestration. The catalog schema/fingerprint helper is included
because the trainer imports it through the catalog loader. Existing Pulumi builds and pins CPU/GPU images and deploys the full
pipeline. The workflow submits the deployed Scheduler request to Vertex, labelled
with the source commit; retrying the workflow resumes its deterministic job ID.

The [retraining policy](../../experiments/pam/reranker-vertex-ai/RETRAINING.md)
describes input checks, skipped jobs, training loss, the six CPU/GPU runs,
the 0.02 MRR@5 gain and 0.90 top-1 floors, and a matched replay against
the confirmed model. Approved versions have a Vertex registry reference.
Changed releases require Cloud Run readiness confirmation before GKE sync.

`Sync published reranker to GKE` runs after a successful training workflow and
hourly at minute 7 UTC, covering monthly publications too. It requires
current-main CI, checks the pointer against its confirmed publication and compares
GKE's loaded model/manifest. A changed model rolls RAG by updating one pod-template
annotation, then verifies the actual loaded manifest. Pending, rejected or
mismatched publications never authorize rollout; unchanged releases are no-ops.
Pulumi ignores the annotation owned by model synchronization, keeping it separate
from image/configuration updates.

GitHub scheduled runs may be delayed.
See [GitHub schedule behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).
Failures stay visible and the next sync retries. A training observation timeout
retains the Vertex job for investigation; it does not cancel paid work. If GKE
cannot load a confirmed release, synchronization fails. It does not rewrite the
global pointer or roll back Cloud Run.

## Recovery and evidence

- OS package refresh: API, RAG, ERE and ML Dockerfiles declare
  `OS_SECURITY_REFRESH` before their `apt-get upgrade` layer. Bump its default
  after a security review so cached builds actually acquire current fixes; an
  unchanged upgrade command can reuse old packages. Rebuild, run the runtime
  packaging audit and `scripts/check_runtime_security.py`, then run affected
  tests. Record remaining unfixable findings. Use the normal gated release and
  check deployed package versions; rebuilding locally does not patch GKE.
- Application rollback: revert the faulty commit on main, then use full CI and
  normal deployment. Do not bypass the current-main guard with an old run.
  Temporary Kubernetes rollbacks must be reconciled with source/Pulumi afterward.
- Model recovery: follow the existing [reranker publication and rollback procedure](../../experiments/pam/reranker-vertex-ai/README.md#release-gate-and-rag-releases). Restore a validated pointer and its matching
  confirmed receipt, then dispatch `sync-gke-reranker.yml`. Keep the threshold.
- Retain Actions URLs, exact SHA, coverage summary, Vertex job ID, model-sync
  receipt and selected GKE images/readiness. Exclude tokens, keys and personal data.
- For the [controlled scaling demonstration](../../docs/milestones/ms5/evidence/release-2026-12-13/scaling.md),
  start with one ready API replica. Raise the autoscaler minimum to two,
  verify readiness and public health, then restore the original minimum in
  a `finally` block. Allow the controller's stabilization window to elapse.
  Verify both the configured minimum and the actual replica count. Keep
  probing public health after scale-down. A [recorded 503](../../docs/milestones/ms5/evidence/release-2026-12-13/scaling.md#health-checks-and-recovery)
  occurred after the deployment already showed one ready replica.
- Authenticated checks: normal Google sign-in; explicit-date Claim and a small
  Discussion; inspect numerical receipts/final reports and reopen durable links.
  Record semantic limitations separately. These are bounded smoke checks.
