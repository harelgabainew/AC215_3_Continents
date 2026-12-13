# Documentation

Start with [local setup](../README.md#setup-and-installation) or [walk through a claim](PROJECT_GUIDE.md). For grading, the [submission guide](milestones/ms5/README.md) pairs each engineering requirement with its evidence and limitations.

## Using the application

| I want to… | Start here |
| --- | --- |
| Run a sample without credentials | [Offline examples and fixture boundaries](../demo/offline/README.md) |
| Analyze new text | [Live startup](../infra/runbooks/startup.md) and [credentials](../infra/runbooks/credentials.md) |
| Understand a calculation or an abstention | [Claim walkthrough](architecture/claim-verification-flow.md) and [confidence policy](engineering/ms4-review-safeguards.md) |
| Compare arguments from several people | [Discussion workflow](architecture/discussion-verification-flow.md) and [AI and employment example](engineering/ai-economy-demo-2026-12-12.md) |
| Understand saved results | [Browser history](../apps/web/README.md#request-history) and [job ownership](../services/api/src/antagonist_api/jobs/README.md) |

## Building and operating the system

| Topic | Authoritative guide |
| --- | --- |
| Requests, components and deployment | [System diagrams](architecture/system-overview.md) · [Architecture guide](architecture/README.md) |
| Code and interfaces | [Web](../apps/web/README.md) · [API](../services/api/README.md) · [Contracts](../packages/contracts/README.md) |
| Data and models | [Inventory](data-inventory.md) · [RAG](../services/rag_api/README.md) · [ERE](../services/ere/README.md) · [Training](../experiments/README.md) |
| Contribution and verification | [Engineering](engineering/README.md) · [Contributing](../CONTRIBUTING.md) · [Test guide](../tests/README.md) |
| Deployment and incidents | [Infrastructure](../infra/README.md) · [Operations](../infra/runbooks/README.md) · [GKE alerts](../infra/runbooks/gke-alerts.md) |

## Design and evidence

[Requirements](SRS.md) and [decisions](decisions/README.md) record design intent. [Evaluation records](research/README.md) and [milestone submissions](milestones/README.md) preserve dated results. Find the [design and sequence diagram](milestones/ms4/application-design/README.md) and [presentation](milestones/ms4/presentation/README.md) in the submitted materials. The [team map](team/README.md) and [project tracker](PROJECT_TRACKER.md) retain ownership and review history.

## Documentation maintenance

Maintain each procedure in its component guide and link to it from this index. Use executable code, contracts, locks and deployment configuration to check implementation claims. Separate default settings, enabled profiles and observed cloud runs.

Keep original dates, failures, authorship and hashes in the corresponding record. Preserve the [completed MS3 review](milestones/ms3/audit/README.md), its pinned November 3 baseline and Harel’s observations. A passing test does not establish independent model acceptance. Before publishing, check incoming anchors, diagrams and commands from a fresh checkout.
