# GKE monitoring policies

The [application stack](../gke-apps/pulumi/Pulumi.dev.yaml) enables both [monitoring policies](../gke-apps/pulumi/monitoring.js). The program validates an existing notification channel in the same project. It does not create recipients.

| Policy | Actual signal | Limit |
| --- | --- | --- |
| GKE dispatch delay | GKE Cloud Tasks queue P95 attempt delay over 300,000 ms for ten minutes | Cannot detect an idle queue that never dispatches |
| GKE service errors | `k8s_container` ERROR logs for API/worker in this cluster and namespace | Not a semantic accuracy or successful-report SLO |

Error notifications are rate limited to one per five minutes. No submitted text
is included by the policy. Both policies use the existing operator-selected
channel. Inspect correlation IDs, queue state, worker readiness and job reason
codes; preserve saved job documents when investigating failures.

## Deployment and delivery evidence

The [GKE release](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49010767545) deployed both policies. A Cloud Monitoring read confirmed that both were enabled and used the existing email channel. The operator received a service error message for the December 13 incident described below. Delivery of the dispatch-delay notification remains unverified.

<details>
<summary>Original December 12 access and rollout record</summary>

December 12 inspection found three existing policies: an enabled **Cloud Run**
error alert and two disabled Cloud Run Discussion policies. None covered GKE.
The existing email notification channel was enabled. The local two-policy GKE
preview was blocked by `secretmanager.versions.access`: the application Pulumi
program reads live provider secret versions even during a targeted preview.
That local preview applied nothing. The subsequent authorized release used the
existing GitHub deployment identity: [GKE release c502e05c](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49010767545)
passed, and a direct Cloud Monitoring read confirmed both GKE policies enabled
and attached to the existing enabled email channel. No email delivery test was
sent; policy activation and end-to-end email receipt are separate evidence.

</details>

## Preview and verify

With the existing authorized deployment identity, preview only the policies:

```powershell
cd infra/gke-apps/pulumi
pulumi preview --stack pamelafahimhlaing-gmail-com-org/antagonist-gke-apps/dev `
  --target 'urn:pulumi:dev::antagonist-gke-apps::gcp:monitoring/alertPolicy:AlertPolicy::gke-dispatch-delay' `
  --target 'urn:pulumi:dev::antagonist-gke-apps::gcp:monitoring/alertPolicy:AlertPolicy::gke-service-errors'
```

Inspect the proposed policies and exported IDs before applying. Read back their enabled state, cluster, namespace and channel after deployment. Record any controlled test separately from organic incidents. Never disrupt the service to trigger an alert or publish source text from a job.

## Triage a scheduled reconciliation error

Cloud Scheduler calls `POST /internal/discussions/reconcile` to find work that
still needs dispatch. A failed sweep alone does not establish a failed analysis.
Check the next Scheduler attempt, outstanding Cloud Tasks and the saved job
states before considering a replay.

1. Match the timestamp, pod and path in the worker logs. If the worker logged
   a 503, check the same pod's credential lifetime in the GKE metadata server
   logs in `kube-system`. Never copy credentials or request bodies into a report.
   On December 13, 2026 at 01:37:04 UTC, GKE returned a token with 60 seconds
   remaining during a background refresh. The worker rejected it at its safety
   margin. The next scheduled retry succeeded at 01:37:15 UTC. The operator
   received the service error email for this event.
2. If the load balancer recorded `failed_to_connect_to_backend` and the worker
   never logged the request, check pod replacements, service endpoints and
   gateway backend health. Refreshing credentials cannot fix this path.
3. After a rollout, confirm a successful Scheduler attempt reached a new worker
   pod and the public API health check succeeds. Pod readiness alone cannot
   confirm that the gateway is routing traffic. Investigate repeated failures
   or growing queues even if an earlier attempt recovered.

## Check Gateway scale-down

On December 13, the [original scaling run](../../docs/milestones/ms5/evidence/release-2026-12-13/scaling.md)
recorded one 503 after the API returned to one replica. Follow-up tracing
matched the failed request's backend address to the removed pod. The server
exited at 12:27:33 UTC, the request started at 12:27:38 and endpoint removal
finished at 12:27:45. One other replica was healthy throughout the observed
transition. Checking the ready count alone missed the failure. See the
[repeat trials and log correlations](../../docs/milestones/ms5/evidence/release-2026-12-13/shutdown-verification.md).

1. Confirm the [rollout overlap, drain and shutdown settings](../gke-apps/pulumi/README.md#gateway-shutdown)
   on both running deployments and their effective Google Cloud backend services.
   Pods created before the change lack the delay on their first retirement.
2. During a controlled scale-down, probe public health and browser preflight
   until at least two minutes after the replica exits. Allow the autoscaler's
   stabilization window and the pre-stop delay to finish. Confirm normal worker
   reconciliation and check for interrupted tasks.
3. For a 503, compare the load balancer's `httpRequest.serverIp` with the pod
   deletion audit record and `detachNetworkEndpoints` request. Compare the
   request timestamp with the server shutdown and detach completion times.
   If the address is absent, timing alone cannot identify the failed endpoint.
4. For `failed_to_pick_backend` during a rollout, compare when the replacement
   pod became ready with when it first served a request. Verify
   `minReadySeconds` and `maxUnavailable` on the Deployment and inspect
   the health of the Gateway backend before retiring more replicas.
