# GKE foundation stack

**Status: phase 1 of the GKE side-by-side copy, proposed December 11, 2026.**
This stack is not part of the live application. The Cloud Run services remain the
production path; see the [current architecture](../../../docs/architecture/current-technical-architecture.md).

Pulumi project `antagonist-gke`, stack `dev`. It creates the foundation for a second,
side-by-side copy of the backend on GKE Autopilot:

| Resource | Name |
| --- | --- |
| VPC (custom mode) | `antagonist-gke` |
| Subnet | `antagonist-gke-us-central1`: nodes `10.30.0.0/24`, pods `10.30.16.0/20`, Services `10.30.8.0/24` |
| Cloud Router and Cloud NAT | `antagonist-gke-router`, `antagonist-gke-nat` |
| Node service account | `antagonist-gke-nodes`, with `roles/container.defaultNodeServiceAccount` and read on the `antagonist`, `antagonist-data`, `antagonist-ere` and `dockerhub` repositories |
| Autopilot cluster | `antagonist-gke`, regional `us-central1`, private nodes, Regular channel, upgrades Saturday and Sunday 06:00 to 12:00 UTC |
| Namespace | `antagonist` |

## Isolation from production

- Only new resources. The stack reads no other stack and changes nothing in
  `antagonist-data-2`, the Chroma VM, Cloud Run or their service accounts.
- The cluster has its own VPC, so Cloud NAT serves GKE only and GKE pods cannot
  reach the production Chroma VM.
- Grants are added members (`IAMMember`, `RepositoryIamMember`); no policy or
  binding is replaced.
- The only API declared is `container.googleapis.com`, with `disableOnDestroy: false`,
  so `pulumi destroy` never disables an API that production uses.
- `tests/index.test.js` checks each of these rules offline.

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

Phase 1 checks:

```sh
# Outbound internet through Cloud NAT
kubectl run nat-check -n antagonist --rm -it --restart=Never \
  --image=curlimages/curl -- curl -sI https://api.stlouisfed.org
```

The `kubeconfig` output calls `gke-gcloud-auth-plugin` and holds no credentials.
The Pulumi Kubernetes provider uses a short-lived access token fetched on each run.

## Cost and teardown

The free tier's monthly credit covers one Autopilot cluster's management fee per
billing account. With no workloads, the remaining costs are Cloud NAT and its
address. Remove everything with `pulumi destroy`; the cluster has
`deletionProtection: false`.
