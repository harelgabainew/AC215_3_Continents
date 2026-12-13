# GKE foundation

Pulumi project `antagonist-gke` provisions the Autopilot cluster that serves the hosted application. The manual [foundation workflow](../../../.github/workflows/deploy-gke.yml) manages the network, cluster and namespace. The [application stack](../../gke-apps/pulumi/README.md) handles ordinary releases.

| Resource | Name |
| --- | --- |
| VPC (custom mode) | `antagonist-gke` |
| Subnet | `antagonist-gke-us-central1`: nodes `10.30.0.0/24`, pods `10.30.16.0/20`, Services `10.30.8.0/24` |
| Cloud Router and Cloud NAT | `antagonist-gke-router`, `antagonist-gke-nat` |
| Node service account | `antagonist-gke-nodes`, with `roles/container.defaultNodeServiceAccount` and read on the `antagonist`, `antagonist-data`, `antagonist-ere` and `dockerhub` repositories |
| Autopilot cluster | `antagonist-gke`, regional `us-central1`, private nodes, Regular channel, upgrades Saturday and Sunday 06:00 to 12:00 UTC |
| Namespace | `antagonist` |

## Network boundary

The cluster has its own VPC and Cloud NAT. The GKE application uses an in-cluster Chroma service. The Cloud Run data network and VM have separate ownership. IAM membership changes are additive. The foundation test suite checks the resource graph without cloud credentials.

## Deploy

```sh
npm ci
npm test
pulumi stack select pamelafahimhlaing-gmail-com-org/dev   # or: pulumi stack init ... the first time
pulumi preview
pulumi up
```

Or run the **Deploy GKE foundation** workflow (`.github/workflows/deploy-gke.yml`) by hand
on `main`. It has no push trigger.

## Use the cluster

```sh
gcloud components install gke-gcloud-auth-plugin
$(pulumi stack output credentialsCommand)
kubectl get ns antagonist
```

## Cost and retirement

The [GKE cost estimate](../../../docs/milestones/ms5/evidence/release-2026-12-13/README.md#estimated-cost) uses measured resource requests, regional list prices and the cluster management fee. It excludes other services and billing credits.

The cluster is on the hosted request path. Retiring it requires a traffic transition, review of outstanding jobs and retention decisions for the application data first. Inspect the Pulumi preview for each stack in dependency order. Local `just teardown` stops Compose only.
