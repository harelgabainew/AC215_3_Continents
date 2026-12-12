# GKE monitoring policies

Defined in `infra/gke-apps/pulumi/monitoring.js`, with `alertsEnabled` and
`notificationChannels` in the stack configuration. Enabling alerts without an
existing channel in the same project fails validation. No recipients are created
or changed by this program.

| Policy | Actual signal | Limit |
| --- | --- | --- |
| GKE dispatch delay | GKE Cloud Tasks queue P95 attempt delay over 300,000 ms for ten minutes | Cannot detect an idle queue that never dispatches |
| GKE service errors | `k8s_container` ERROR logs for API/worker in this cluster and namespace | Not a semantic accuracy or successful-report SLO |

Error notifications are rate limited to one per five minutes. No submitted text
is included by the policy. Both policies use the existing operator-selected
channel. Inspect correlation IDs, queue state, worker readiness and job reason
codes; preserve saved job documents when investigating failures.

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

With the existing authorized deployment identity, preview only the policies:

```powershell
cd infra/gke-apps/pulumi
pulumi preview --stack pamelafahimhlaing-gmail-com-org/antagonist-gke-apps/dev `
  --target 'urn:pulumi:dev::antagonist-gke-apps::gcp:monitoring/alertPolicy:AlertPolicy::gke-dispatch-delay' `
  --target 'urn:pulumi:dev::antagonist-gke-apps::gcp:monitoring/alertPolicy:AlertPolicy::gke-service-errors'
```

Inspect the plan before applying. The policies should be the only cloud-resource
changes; the stack's exported alert IDs also change. After application, read back
enabled state, exact GKE filters and channel association. A separately coordinated
synthetic alert plus an operator-confirmed receipt is required to claim end-to-end
notification delivery. Do not intentionally break production or publish a user's
source text as an alert test.
