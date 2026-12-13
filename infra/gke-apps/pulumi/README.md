# GKE application stack

The `antagonist-gke-apps` project deploys the backend selected by [Firebase Hosting](../../../apps/pulumi/Pulumi.dev.yaml). The [foundation stack](../../gke/pulumi/README.md) owns the cluster and namespace. The [application workflow](../../../.github/workflows/deploy-gke-apps.yml) runs on main pushes and waits for the tested commit and its required image deployments.

## Workloads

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

## Gateway shutdown

During a rolling update, the API and worker keep the old replica until its
replacement has been ready for 60 seconds. The [Deployment availability
setting](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#min-ready-seconds)
works with `maxUnavailable: 0` and `maxSurge: 1`. This overlap allows time
for the Gateway to route to a new endpoint. It adds about a minute per
replacement and leaves the autoscaler limits unchanged.

When a replica leaves the API or worker pool, the server must continue accepting
requests while the Gateway removes its endpoint. The [backend policy](gateway.js)
drains existing connections. The [pod lifecycle](workload.js) delays the stop
signal with a native Kubernetes sleep for the drain duration plus 60 seconds
of propagation time, following [GKE guidance](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/load-balancing).

| Workload | Connection drain | Pre-stop delay | Total grace | Time left after delay |
| --- | ---: | ---: | ---: | ---: |
| API | 60 s | 120 s | 450 s | 330 s |
| Worker | 120 s | 180 s | 600 s | 420 s |

The [workload settings](index.js) keep the API and worker request timeouts at
330 and 960 seconds. A long worker stage can still exceed the shutdown budget.
Check lease recovery and task retries if interrupted. RAG and ERE have no
Gateway hook. During an update, old replicas may take longer to exit.
Check the [Gateway logs after scale-down](../../runbooks/gke-alerts.md#check-gateway-scale-down).

## Image and configuration sources

The stack reads the Cloud Run image digests, entry points and configuration. It overrides service addresses, job storage, queue, worker identity and reconciler settings. The [stack configuration](Pulumi.dev.yaml) selects in-cluster RAG and ERE, enables alerts and sets the shared demo allowance. Pulumi resolves pinned provider secrets during deployment. An operator with read-only cluster access may lack permission to preview the stack.

The standby Cloud Run path uses a separate database and queue. Keep existing jobs on their original backend until they finish. Changing `apiUrlOverride` switches the browser destination without copying data.

## Deploy

A normal release follows the [automated process](../../runbooks/ms5-release-automation.md). For manual recovery, `just deploy` dispatches the existing workflow for remote main. It cannot deploy local edits. To inspect the Pulumi program from this directory, use the authorized stack and review the preview before any infrastructure change.

```sh
npm ci
npm test
pulumi stack select pamelafahimhlaing-gmail-com-org/dev
pulumi preview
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

Check that the new API and worker image digests match the expected build. Wait for a successful Scheduler attempt recorded by the replacement worker. Inspect public health through the gateway, then check the RAG and ERE services from the cluster.

```sh
kubectl -n antagonist get hpa
kubectl get --raw /api/v1/namespaces/antagonist/services/rag:8001/proxy/ready
kubectl get --raw /api/v1/namespaces/antagonist/services/ere:8003/proxy/api/v1/ready
```

Compare the loaded reranker against the confirmed publication. Check one signed-in Claim and Discussion separately when verifying end-user behavior. See [gateway failures and alerts](../../runbooks/gke-alerts.md).

## Ingestion and recovery

The suspended ingest CronJob supplies the template for a one-off job. Index input changes select ingestion automatically. For an intentional repair use the documented workflow input. Verify the index version and counts before sending evaluation traffic. Preserve the Chroma volume and job records during recovery. The [initial deployment procedure](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/infra/gke-apps/pulumi/README.md) records the original staged cutover.
