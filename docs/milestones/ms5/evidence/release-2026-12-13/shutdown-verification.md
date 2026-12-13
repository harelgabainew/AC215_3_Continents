# API scale-down verification

**December 13, 2026 · GKE Autopilot · us-central1 · All times UTC**

[Original scaling log](scaling.md) · [Shutdown fix `37ebf76f`](https://github.com/harelgabainew/AC215_3_Continents/commit/37ebf76faf97632e88523d30ba63e41cf1295f08) · [23 CI jobs](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49111028604) · [GKE deployment](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49111028640)

**All 2,248 probes passed across three API scale-downs.** Cloud Logging recorded zero gateway 5xx responses between 12:52:51 and 13:18:35. All 26 scheduled worker reconciliation calls in that window returned 200.

## What caused the 503

In the [first run](scaling.md#health-checks-and-recovery), the public load balancer tried to reach a pod that had already stopped. The failed request at 12:27:38.548 had the same backend address as the pod that exited at 12:27:33.151. The endpoint removal operation finished 12.518 seconds after exit. Another replica was ready throughout the transition.

The fix keeps the API listening for 120 seconds after deletion starts. Google Cloud drains connections for 60 seconds. The worker uses 180 and 120 seconds respectively. We checked both the running pods and the effective backend services. [Pulumi settings and shutdown budgets](../../../../../infra/gke-apps/pulumi/README.md#gateway-shutdown).

## Measurements with the shutdown fix

Each trial raised the API autoscaler minimum from one to two, waited for both pods to become ready, then restored the minimum to one. The maximum stayed at three. The extra pod exited and the surviving API replica remained ready. This exercised controlled scaling at low load.

| Trial | Probe window | Two ready | One pod left | Health 200 | Preflight 200 |
| --- | --- | --- | --- | ---: | ---: |
| 1 | 12:52:51–12:57:38 | 12:53:16 | 12:55:26 | 286 | 286 |
| 2 | 12:58:25–13:03:54 | 12:58:50 | 13:01:41 | 328 | 328 |
| 3 | 13:04:02–13:18:33 | 13:04:22 | 13:16:28 | 510 | 510 |

The margin below is the server exit time minus the completion of the Google Cloud endpoint removal operation. A positive margin means the server was still running when the operation finished. Times are truncated to milliseconds. Differences use the original timestamps.

| Trial | Pod deletion started | Endpoint removed | Server exited | Margin |
| --- | --- | --- | --- | ---: |
| Original | 12:27:33.007 | 12:27:45.669 | 12:27:33.151 | −12.518 s |
| 1 | 12:53:22.644 | 12:54:35.466 | 12:55:22.794 | +47.328 s |
| 2 | 12:59:38.493 | 13:00:53.305 | 13:01:38.680 | +45.375 s |
| 3 | 13:14:25.841 | 13:15:42.349 | 13:16:26.034 | +43.685 s |

Trial 1 verified shutdown timing. Only the surviving backend served probes. A local check treated the normal Deployment generation changes as a new rollout. The audit log showed just the two scaling operations and we confirmed the original autoscaler settings independently. Subsequent trials checked the rollout revision and configuration separately from replica count.

In trials 2 and 3, we held both replicas ready for an extra 40 seconds. Both served requests. **Nine requests reached retiring replicas after deletion began** (four in trial 2 and five in trial 3). All returned 200. The last arrived 5.865 seconds into the third shutdown. That trial also exercised the autoscaler's `ScaleDownStabilized` state. We slowed probes to six-second intervals during the middle of the wait and returned to one second before retirement.

## First rollout and limits

The transition from the old pods to `37ebf76f` included **25 HTTP 503 responses in 730 probes**. These occurred between 12:50:24 and 12:50:46, before the repeat trials. The old pods had no shutdown delay. Of the 20 connection failures, five named the old API backend and 15 omitted its address. Five more requests failed with `failed_to_pick_backend`.

The replacement API reported ready at 12:50:23. The first successful probe we saw on its address was at 12:50:44. A subsequent change adds 60 seconds of overlap before a rolling update can retire a ready predecessor. The trials above measure the shutdown fix on `37ebf76f` and predate that additional rollout guard.

The probes cover public health and browser access checks. They cannot guarantee continuous availability. We did not force worker scale-down or interrupt a long analysis. [Incident checks](../../../../../infra/runbooks/gke-alerts.md#check-gateway-scale-down) explain how to investigate a recurrence.

## How to repeat the checks

1. Follow the [controlled scaling procedure](scaling.md#commands-used) with an idle API. Save the autoscaler settings. Restore the minimum in a `finally` block and compare the final settings with the original.
2. From before scaling until at least two minutes after the retiring pod exits, issue paired HTTPS requests about once a second. Expect `GET /api/v1/health` to return 200 with `status=ok`. For `OPTIONS /api/v1/examples`, send the production web origin, requested method `GET` and requested header `authorization`. Verify that the response permits that origin and header. Poll pod readiness and deletion separately.
3. In Cloud Logging, match the deleted pod's address to `httpRequest.serverIp` and the `detachNetworkEndpoints` request. Pair the start and completion by operation ID. Use the same pod's `Finished server process` timestamp to compute the margin. Check the gateway for 5xx responses and the worker for reconciliation failures.
