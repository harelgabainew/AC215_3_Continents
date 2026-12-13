# GKE scaling, latency and cost

[Submission guide](../../README.md) · [Scaling commands and log](scaling.md) · [Scale-down fix and repeat trials](shutdown-verification.md) · [Coverage inventory](coverage.md)

**Project** `the-antagonist-513806` · **Cluster** `antagonist-gke` · **Region** `us-central1` · **Namespace** `antagonist`

| Question | Result | Evidence |
| --- | --- | --- |
| Can the API scale up and back down? | Ready replicas went 1 → 2 → 1. One health probe returned 503 after scale-down. All 20 follow-up probes returned 200. | [Commands and timeline](scaling.md) · [Raw log](scaling.txt) |
| How quickly does a user get a job acknowledgment? | Median server time was 537 ms for Claim and 561 ms for Discussion. | [Request timing](#measured-latency) |
| How much did the sampled resources cost at list price? | Approximately **US$7.37** for container requests plus **US$2.40** for cluster management over 24 hours, before credits. | [Cost calculation and exclusions](#estimated-cost) |

The request and resource measurements cover **December 12 at 12:00 UTC to December 13 at 12:00 UTC, 2026**. This interval spans deployments and ends before the separate scaling exercise. The [December 13 deployment](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49105968627) tested [`6feae85e`](https://github.com/harelgabainew/AC215_3_Continents/tree/6feae85e8d9b00a363018d1102e5d344919fc7c7). The 24-hour observations cannot be attributed to this revision alone.

## Measured latency

The API acknowledges new work with HTTP 202. Workers process tasks asynchronously, and a single job can involve many requests. A [saved Discussion](../release-2026-12-12/discussion-summary.json) took **222.26 seconds** from creation to its last update. It completed all 14 stages and returned three reports with one unresolved check. This single example includes time between stages. It does not establish a typical completion time.

Cloud Logging recorded the following server durations in milliseconds. The table groups HTTP POST attempts by container, route and status. The median averages the middle pair for even counts. P95 uses the value at rank `ceil(0.95 × count)` in ascending order. With fewer than 20 observations this is the largest observed value.

| Operation | HTTP | Attempts | Median ms | P95 ms |
| --- | ---: | ---: | ---: | ---: |
| API · accept Claim preparation | 202 | 9 | 536.60 | 1,147.20 |
| API · accept Discussion | 202 | 14 | 561.35 | 1,333.20 |
| Worker · Claim task | 200 | 13 | 9,133.00 | 14,009.40 |
| Worker · Discussion task | 200 | 188 | 2,834.05 | 18,377.40 |
| RAG · search | 200 | 60 | 436.85 | 987.30 |
| ERE · relationship analysis | 200 | 7 | 736.60 | 3,183.30 |
| Worker · scheduled reconciliation | 200 | 1,436 | 251.35 | 609.70 |

**Other outcomes.** The API rate-limited one Claim and two Discussion submissions (429). Ten reconciliation attempts returned 503. The last of those was at 09:27 UTC on December 13. The [incident guide](../../../../../infra/runbooks/gke-alerts.md) documents a confirmed retry for one event. These entries count attempts, including retries. They cannot establish the number of failed user jobs. The [complete aggregate](#request-aggregates) includes rejected and unmatched requests.

## Estimated cost

The cluster uses GKE Autopilot. We applied the [Google Cloud Iowa on-demand rates](https://cloud.google.com/kubernetes-engine/pricing) to the container resources requested during the observation window. No billing export was visible in the project. The estimates below use list prices before discounts, taxes and any free-tier credits.

| Resource | Measured quantity or assumption | USD per unit | Estimated USD |
| --- | ---: | ---: | ---: |
| CPU | 132.0875 vCPU-hours | 0.0445 | 5.8779 |
| Memory | 294.2875 GiB-hours | 0.0049225 | 1.4486 |
| Ephemeral storage | 312.2333 GiB-hours | 0.0001389 | 0.0434 |
| Cluster management | 24 cluster-hours | 0.10 | 2.4000 |
| **Total for these items** | | | **9.77** |

Keeping a second API replica for an extra hour at the observed requests adds approximately **US$0.0496** (one vCPU, 1 GiB memory and 1 GiB ephemeral storage). The management fee is per cluster. The [older Cloud Run warm-instance comparison](../../../../../services/rag_api/pulumi/README.md#operations-and-cost) covers a separate service.

**Scope.** This estimate excludes persistent disks, load balancing, Cloud NAT, network traffic, logging, Firestore, Cloud Tasks, Firebase, Vertex AI, third-party providers and other workloads outside the sample. Minute sampling can miss short-lived pods or include only part of a rollout. The figure cannot be used as a total project bill or a cost per completed claim.

### Resource observations

Cloud Monitoring supplies [Kubernetes request metrics](https://cloud.google.com/monitoring/api/metrics_kubernetes) every 60 seconds. Each sample represents one container for about one minute. The three series had equal sample counts for each container. Each resource value was constant per sample for that container. Totals include concurrent pods during deployment as observed, including the always-running storage sidecar.

| Container | Samples per metric | vCPU | Memory GiB | Ephemeral GiB | Estimated USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| api | 1,440 | 1 | 1 | 1 | 1.1895 |
| worker | 1,440 | 1 | 1 | 1 | 1.1895 |
| rag | 1,442 | 2 | 8 | 4 | 3.0988 |
| ere | 1,441 | 1 | 1 | 1 | 1.1903 |
| gke-gcsfuse-sidecar | 1,441 | 0.25 | 0.25 | 5 | 0.3134 |
| chroma | 1,440 | 0.25 | 1 | 1 | 0.3885 |

To reproduce the calculation, query Cloud Monitoring time series for the project, cluster, namespace and window above. Use resource type `k8s_container` and the following three metrics.

- `kubernetes.io/container/cpu/request_cores`
- `kubernetes.io/container/memory/request_bytes`
- `kubernetes.io/container/ephemeral_storage/request_bytes`

Convert bytes to GiB by dividing by 2³⁰. For each container and metric, sum the raw samples and divide by 60 to estimate resource-hours. Multiply by the matching hourly rate. Add the cluster fee once. Compute totals before rounding.

### Request aggregates

This table preserves all groups from the same 24-hour window. It omits user data, bodies, and job identifiers. Each line lists container, route, HTTP status, count, median ms and P95 ms.

```text
api  /  404  6  0.80  1.20
api  /api/v1/analyze  401  2  3.25  5.20
api  /api/v1/discussions  202  14  561.35  1333.20
api  /api/v1/discussions  429  2  520.25  614.50
api  /api/v1/discussions/{id}/cancel  200  1  347.00  347.00
api  /api/v1/discussions/{id}/preparation  202  5  463.20  604.80
api  /api/v1/preparations  202  9  536.60  1147.20
api  /api/v1/preparations  429  1  630.80  630.80
api  /api/v1/preparations/{id}/assessment  202  6  428.65  610.60
api  /api/v1/preparations/{id}/cancel  200  1  197.10  197.10
worker  /internal/discussions/reconcile  200  1436  251.35  609.70
worker  /internal/discussions/reconcile  503  10  135.10  159.80
worker  /internal/discussions/run  200  188  2834.05  18377.40
worker  /internal/preparations/run  200  13  9133.00  14009.40
rag  /search  200  60  436.85  987.30
ere  /api/v3/relationships/analyze  200  7  736.60  3183.30
```

To check the data while the logs are retained, use this filter in Logs Explorer for the project above. Keep only `jsonPayload.path`, `jsonPayload.status_code`, `jsonPayload.duration_ms` and the container name. Replace job identifiers with `{id}` before grouping. The read used a limit of 5,000 entries per container. No container reached the limit.

```text
resource.type="k8s_container"
resource.labels.cluster_name="antagonist-gke"
resource.labels.namespace_name="antagonist"
(resource.labels.container_name="api" OR resource.labels.container_name="worker" OR
 resource.labels.container_name="rag" OR resource.labels.container_name="ere")
jsonPayload.method="POST"
jsonPayload.duration_ms:*
timestamp>="2026-12-12T12:00:00Z"
timestamp<"2026-12-13T12:00:00Z"
```
