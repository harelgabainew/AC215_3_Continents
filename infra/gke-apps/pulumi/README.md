# GKE apps stack

**Status: phases 2 to 5 of the GKE side-by-side copy, proposed December 11, 2026.**
The site calls this copy only while the Hosting stack's `apiUrlOverride` is set to its
`gkeUrl` ([apps/pulumi](../../../apps/pulumi/README.md)); otherwise users stay on the Cloud
Run services in the [current architecture](../../../docs/architecture/current-technical-architecture.md).
The main-release workflow automatically runs this stack after successful exact-commit
CI and applicable Cloud Run deployments. It copies their live images and waits for
GKE rollout/readiness. See [release automation](../../runbooks/ms5-release-automation.md).

Pulumi project `antagonist-gke-apps`, stack `dev`. It runs a second copy of the analysis
API and the Discussion worker on the cluster from [infra/gke](../../gke/pulumi/README.md),
at its own HTTPS hostname, plus Chroma, an ingest job, RAG and ERE. The `components`
setting lists the parts that exist; `rag` and `ere` (`cloudrun` or `cluster`) pick what the
GKE API and worker call. A `cloudrun` backend is called with ID tokens.

| Part | What |
| --- | --- |
| API | Deployment `api`, 1 vCPU / 1 GiB, 1 to 3 replicas; the live `antagonist-api` image and env |
| Worker | Deployment `worker`, 1 vCPU / 1 GiB, 1 to 2 replicas; the live `antagonist-api-discussion` image, command and env |
| Discussion | Firestore database `antagonist-gke-discussion`, Cloud Tasks queue `antagonist-gke-discussion` (one stage at a time), Cloud Scheduler job `antagonist-gke-reconcile`; production's daily job limit unless `maxDailyJobs` is set |
| Accounts | `antagonist-gke-api`, `-worker`, `-tasks`, `-reconciler`, bound through Workload Identity |
| Chroma | StatefulSet `chroma`, 0.25 vCPU / 1 GiB, a 10 GiB `standard-rwo` disk at `/data`; the data stack's `chromaImage` |
| Ingest | Suspended CronJob `ingest` used as a template, 2 vCPU / 8 GiB; the live `antagonist-ingest` job's image, command and env, with `CHROMA_URL=http://chroma:8000` |
| RAG | Deployment `rag`, 2 vCPU / 8 GiB, one replica, TCP probes; the live `antagonist-rag` image and env, with in-cluster Chroma and read access to the reranker release bucket |
| ERE | Deployment `ere`, 1 vCPU / 1 GiB, 1 to 2 replicas; the live `antagonist-ere` image and env, with the live bundle folder of `the-antagonist-513806-ere-bundles` mounted read-only through Cloud Storage FUSE at the same path |
| Entry | Global IP `antagonist-gke-gateway`, `antagonist-gke.endpoints.the-antagonist-513806.cloud.goog`, a Google-managed certificate, Gateway `public`; `/internal/` goes to the worker |

## How the copy follows production

The stack reads the live Cloud Run API and worker with a data source and copies their
image, command and environment. It then overrides the Discussion database, queue, task
and reconciler accounts and worker URL, optionally lowers the daily limit, and adds `K_SERVICE`, which the code
reads as "running hosted". Provider keys are read from the Secret Manager versions the
live services pin and written to Kubernetes Secrets; pods get no Secret Manager access.
The automatic GKE release runs the stack after relevant image deployments complete.

## Isolation from the Cloud Run stack

- The GKE stack does not modify the Cloud Run application resources. Cloud Run, Secret Manager and
  the production Discussion database, queue and reconciler are only read.
- Every grant is an added IAM member. The only grants on existing resources are
  `roles/run.invoker` on Cloud Run `antagonist-rag` and `antagonist-ere` for the two new
  accounts, while `rag` and `ere` are `cloudrun`, and object read on the reranker release
  bucket for `antagonist-gke-rag` and on the ERE bundle bucket for `antagonist-gke-ere`.
- GKE Chroma has its own index. The cluster's VPC cannot reach the production Chroma VM.
- The Firestore grant is limited by an IAM condition to `antagonist-gke-discussion`.
- `tests/index.test.js` checks these rules offline.

## Deploy

```sh
npm ci
npm test
pulumi stack select pamelafahimhlaing-gmail-com-org/dev
pulumi preview
pulumi up
```

The **Deploy GKE apps** workflow runs on main pushes; manual dispatch remains
available for recovery on the current tested main commit.

The certificate becomes active 15 to 60 minutes after the hostname resolves to the
Gateway's IP. Until then HTTPS requests fail, and so do Cloud Tasks and the reconciler.

```sh
gcloud compute ssl-certificates describe "$(pulumi stack output certificate)" --global \
  --format='value(managed.status,managed.domainStatus)'
curl -sS "$(pulumi stack output gkeUrl)/api/v1/health"
```

## Checks

```sh
# The pods, the Gateway and its address
kubectl -n antagonist get deploy,pods,svc,gateway,httproute
kubectl -n antagonist logs deploy/worker

# Smoke checks against the GKE URL (401 without a valid token is expected)
python3 ../../../scripts/post_deploy_smoke.py --check api \
  --api-url "$(pulumi stack output gkeUrl)" --web-url https://the-antagonist-513806.web.app
```

End to end: run the web app locally with `/app-config.json` pointing at the GKE URL
(Firebase allows sign-in from `localhost`), then run one analysis and one Discussion. The
Discussion appears only in `antagonist-gke-discussion`.

## Phase 3: fill the index, then switch RAG

```sh
# 1. Fill the GKE index (about as long as the Cloud Run ingest job)
kubectl -n antagonist create job --from=cronjob/ingest ingest-initial
kubectl -n antagonist wait --for=condition=complete job/ingest-initial --timeout=60m

# 2. RAG must report ready with the same index and reranker as Cloud Run RAG
kubectl -n antagonist rollout status deployment/rag --timeout=10m
kubectl get --raw /api/v1/namespaces/antagonist/services/rag:8001/proxy/ready

# 3. Switch the GKE callers, while no GKE Discussion is in progress (jobs pin RAG_API_URL)
pulumi config set rag cluster && pulumi up
```

`rag: cluster` gives the GKE API and worker `RAG_API_URL=http://rag:8001` with a blank
`RAG_AUTH`, and removes their invoker grants on Cloud Run RAG. Back out with `rag: cloudrun`.

Index-input changes automatically select ingest after `deploy-data.yml`; manual
recovery can set `ingest`. Confirmed reranker publications are observed by
**Sync published reranker to GKE**, which rolls RAG only when its loaded manifest
differs. The training pipeline still confirms Cloud Run first. The model-sync job
owns the `antagonist/model-manifest` pod annotation; Pulumi ignores that annotation.

## Phase 4: check the bundle, then switch ERE

```sh
# 1. ERE must report the same bundle (run_id, report_sha256) as Cloud Run ERE
kubectl -n antagonist rollout status deployment/ere --timeout=10m
kubectl get --raw /api/v1/namespaces/antagonist/services/ere:8003/proxy/api/v1/ready

# 2. Switch the GKE callers, while no GKE Discussion is in progress (jobs pin ERE_API_URL)
pulumi config set ere cluster && pulumi up
```

`ere: cluster` gives the GKE API and worker `ERE_API_URL=http://ere:8003` with a blank
`ERE_AUTH`, and removes their invoker grants on Cloud Run ERE. Back out with `ere: cloudrun`.

The pod mounts the folder the live service mounts, so a new ERE bundle reaches the GKE
copy when this stack is rerun after the ERE deploy.

## Teardown

`pulumi destroy` removes everything here, including the test database, except Chroma's
disk: StatefulSet claims outlive it. Delete it with
`kubectl -n antagonist delete pvc data-chroma-0` before destroying the cluster. A deleted Cloud
Tasks queue name cannot be reused for about seven days, and a deleted Cloud Endpoints
name for 30 days.
