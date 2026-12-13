# API replica demonstration

**December 13, 2026 · GKE Autopilot · us-central1**

[Deployment](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49105968627) · [Raw UTC log](scaling.txt) · [Latency and cost](README.md)

We temporarily raised the API Horizontal Pod Autoscaler (HPA) minimum from one to two and restored it to one. The maximum stayed at three. This measures a controlled capacity change. No traffic generator was used.

| UTC | Observation | HPA minimum | Desired | Ready | Available |
| --- | --- | ---: | ---: | ---: | ---: |
| 12:17:06.438 | Before change | 1 | 1 | 1 | 1 |
| 12:17:08.925 | Minimum raised | 2 | 1 | 1 | 1 |
| 12:17:34.961 | Two replicas ready | 2 | 2 | 2 | 2 |
| 12:17:39.337 | Minimum restored | 1 | 2 | 2 | 2 |
| 12:27:30.269 | Last sample with two ready | 1 | 2 | 2 | 2 |
| 12:27:36.868 | Back to one ready | 1 | 1 | 1 | 1 |
| 12:27:38.397 | Final check | 1 | 1 | 1 | 1 |

The second replica was first observed ready **27.3 seconds** after the patch returned. After the original minimum was restored, the first observation of one ready replica took **598.9 seconds**. Polling places an upper bound on each wait. During the second wait the HPA reported `ScaleDownStabilized`. The [application stack](../../../../../infra/gke-apps/pulumi/index.js#L248) sets a 600-second stabilization window. The two ready replicas persisted through that window even though the minimum was already one.

### Health checks and recovery

**99 of 100 probes returned HTTP 200 during the demonstration.** The last probe returned 503 after the deployment reported one ready replica. The command exited with an error after the minimum had been restored and verified. **All 20 follow-up probes returned 200**. The last successful probe before the error and the first follow-up were about 14 seconds apart. The exact duration of the interruption is unknown.

| Load balancer timestamp (UTC) | HTTP | Status detail |
| --- | ---: | --- |
| 12:27:37.031229 | 200 | `response_sent_by_backend` |
| 12:27:38.548366 | 503 | `failed_to_connect_to_backend` |
| 12:27:50.909817 | 200 | `response_sent_by_backend` |

The load balancer could not reach a backend for the failed probe. The timing alone cannot identify which endpoint it tried. See the [incident runbook](../../../../../infra/runbooks/gke-alerts.md) for the distinction between gateway failures and worker errors.

For the **99 successful probes in the original run**, the median round-trip time was **210.1 ms** and P95 was **342.8 ms**. Each probe used a new HTTPS request from the operator's workstation, timed through decoding the JSON response. P95 uses the nearest rank. The probes sampled availability at intervals. They do not establish uninterrupted service, throughput or full analysis latency.

## How to read the log

Each state row gives UTC time, phase, HPA minimum, desired, updated, ready and available replicas. A health row records the public status code and elapsed milliseconds when the client completed the request. The original client raised an exception before printing a health row for the final 503. The log separates the initial output, deployment events, filtered load balancer observations and follow-up probes. A `minimum` row marks an acknowledged patch. The log contains no credentials, request bodies or user identifiers.

## Commands used

The read-only checks below inspect the target and controller behavior. The Python block contains the exact `kubectl` arguments, JSON patches and rollback used in this run. The observer and the patches use the same named cluster context and namespace.

```sh
kubectl config current-context
kubectl --context=gke_the-antagonist-513806_us-central1_antagonist-gke -n antagonist get hpa/api deployment/api
kubectl --context=gke_the-antagonist-513806_us-central1_antagonist-gke -n antagonist describe hpa api
kubectl -n antagonist get events --field-selector involvedObject.kind=Deployment,involvedObject.name=api -o custom-columns='REASON:.reason,TIME:.lastTimestamp,TEXT:.message'
```

**Rerunning the script changes the live API replica minimum and incurs compute charges.** Use an authorized GKE context, Python 3 and `kubectl` during a quiet period with no rollout or other scaling changes. Save the block below as `scale.py` in a scratch directory. Run `python -B -u scale.py > scaling.txt` there. Keep the original [log](scaling.txt) unchanged.

The script checks the starting replica counts, tests the HPA identity and previous minimum before each patch and restores the minimum in `finally`. A forced process exit or lost access can interrupt cleanup. In that case, inspect the HPA and deployment above, confirm the change is still yours and restore the original minimum before repeating the test. Leave traffic-driven scaling to the controller.

<details>
<summary>Show the executed Python script</summary>

```python
import datetime as dt
import json
import subprocess
import time
import urllib.request

context = "gke_the-antagonist-513806_us-central1_antagonist-gke"
url = "https://antagonist-gke.endpoints.the-antagonist-513806.cloud.goog/api/v1/health"


def kubectl(*args):
    cmd = ["kubectl", "--context", context, "-n", "antagonist", "--request-timeout=12s"]
    return json.loads(subprocess.check_output([*cmd, *args, "-o", "json"], timeout=25))


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


def probe():
    start = time.perf_counter()
    with urllib.request.urlopen(url, timeout=10) as response:
        ok = response.status == 200 and json.load(response).get("status") == "ok"
    elapsed = (time.perf_counter() - start) * 1000
    print(stamp(), "health", response.status, f"{elapsed:.1f}", flush=True)
    if not ok:
        raise RuntimeError("Health check failed")


def observe(label):
    hpa = kubectl("get", "hpa/api")
    dep = kubectl("get", "deployment/api")
    spec, status = dep["spec"], dep["status"]
    numbers = (spec["replicas"], status.get("updatedReplicas", 0),
               status.get("readyReplicas", 0), status.get("availableReplicas", 0))
    print(stamp(), label, hpa["spec"]["minReplicas"], *numbers, flush=True)
    probe()
    return hpa, numbers


def change(old, new):
    patch = [
        {"op": "test", "path": "/metadata/uid", "value": uid},
        {"op": "test", "path": "/spec/minReplicas", "value": old},
        {"op": "replace", "path": "/spec/minReplicas", "value": new},
    ]
    kubectl("patch", "hpa/api", "--type=json", "-p", json.dumps(patch))
    print(stamp(), "minimum", old, "->", new, flush=True)


def wait_for(count, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        hpa, numbers = observe("waiting")
        if hpa["spec"]["minReplicas"] == count and numbers == (count,) * 4:
            return
        time.sleep(5)
    raise TimeoutError(f"Expected {count} ready API replicas")


hpa, numbers = observe("before")
uid = hpa["metadata"]["uid"]
spec = hpa["spec"]
if (spec["scaleTargetRef"]["name"] != "api" or spec["minReplicas"] != 1
        or spec["maxReplicas"] != 3 or numbers != (1, 1, 1, 1)):
    raise RuntimeError("Unexpected starting state")
try:
    change(1, 2)
    wait_for(2, 240)
    observe("serving")
finally:
    current = kubectl("get", "hpa/api")
    if current["metadata"]["uid"] == uid and current["spec"]["minReplicas"] == 2:
        change(2, 1)
    wait_for(1, 720)
observe("after")
```

</details>

<details>
<summary>Verify the failed health request and repeat the read-only probes</summary>

In Google Cloud Logs Explorer, use the following filter in the deployment project. Inspect the timestamp, HTTP status and `jsonPayload.statusDetails`. The health check uses the public API hostname, so these logs cover the gateway as well as the service.

```text
resource.type="http_load_balancer"
httpRequest.requestUrl:"antagonist-gke.endpoints.the-antagonist-513806.cloud.goog/api/v1/health"
timestamp>="2026-12-13T12:17:00Z"
timestamp<"2026-12-13T12:28:18Z"
```

The separate Python check below made 20 requests after the script exited. It did not change replica counts.

```python
import datetime as dt
import time
import urllib.request as req
import urllib.error as err
import json
url = "https://antagonist-gke.endpoints.the-antagonist-513806.cloud.goog/api/v1/health"
for i in range(20):
    start = time.perf_counter()
    try:
        with req.urlopen(url,timeout=10) as response:
            outcome = "200" if response.status == 200 and json.load(response).get("status") == "ok" else "unexpected"
    except err.HTTPError as ex:
        outcome = str(ex.code)
    except Exception as ex:
        outcome = type(ex).__name__
    print(dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"), "health", outcome, f"{1000*(time.perf_counter()-start):.1f}",flush=True)
    time.sleep(1)
```

</details>
