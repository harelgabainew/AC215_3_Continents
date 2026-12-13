# Infrastructure

[Firebase Hosting](../apps/pulumi/README.md) serves the [web application](https://the-antagonist-513806.web.app). Its [API origin](../apps/pulumi/Pulumi.dev.yaml) selects the GKE gateway. See the [deployment diagram](../docs/architecture/system-overview.md) and [operating runbooks](runbooks/README.md).

## Cloud operations

| Layer | Owner in this repository | Release behavior |
| --- | --- | --- |
| Cluster, networking and namespace | [GKE foundation](gke/pulumi/README.md) | Separate manual workflow for foundation changes |
| Application, worker, data services and gateway | [GKE applications](gke-apps/pulumi/README.md) | Automatic after full CI and required service deployments for current main |
| Images and configuration | [API](../services/api/pulumi/README.md), [RAG](../services/rag_api/pulumi/README.md) and [ERE](../services/ere/pulumi/README.md) | Pulumi reads the Cloud Run image digests and configuration and applies GKE-specific overrides |
| Identity and delivery | [Authentication](../services/auth/pulumi/README.md), [Hosting](../apps/pulumi/README.md) and [CI identity](ci/pulumi/README.md) | Firebase sign-in, web deployment and GitHub federation |
| Index and models | [Data stack](../services/data/pulumi/README.md), [training](../experiments/README.md) and [model synchronization](runbooks/ms5-release-automation.md) | Separate index ingestion and gated model publication |

## Request and storage boundaries

The gateway forwards public API requests and authenticated internal task requests to different services. Cloud Tasks schedules work. Cloud Scheduler reconciles pending dispatches. The GKE job database, queue and persistent Chroma volume are separate from Cloud Run state. The standby Cloud Run reconciler is paused.

The GKE API scales from one to three replicas. The worker and ERE each scale from one to two. RAG has one replica. [Scaling evidence](../docs/milestones/ms5/evidence/release-2026-12-12/README.md) records a controlled change in the minimum replica count. It does not establish throughput or zero downtime.

## Release checks

Use the [release runbook](runbooks/ms5-release-automation.md) for promotion, rollback and model refresh. Validate the public gateway, the next successful Scheduler call to the new worker, the queue and the RAG and ERE readiness responses. A completed Kubernetes rollout can precede gateway recovery. See [alert triage](runbooks/gke-alerts.md).

For local Compose commands, start with [the application quickstart](../README.md#setup-and-installation). Local teardown preserves volumes and does not change cloud infrastructure.
