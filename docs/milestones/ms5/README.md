# Engineering submission guide

[Open the app](https://the-antagonist-513806.web.app) · [Run the offline example](../../../demo/offline/README.md) · [System diagrams](../../architecture/system-overview.md) · [Requirements](https://harvard-iacs.github.io/2026-AC215/milestone5/)

## What to verify

| Requirement | Implementation | Evidence and limits |
| --- | --- | --- |
| Backend tests and coverage | [CI workflow](../../../.github/workflows/test.yml) requires 70% across API, RAG and ERE. | [CI for 3c8b4b5b](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49096601266) passed 23 jobs. Backend line coverage was 5,507 of 5,886 lines, **93.56%**. |
| Browser and API integration | The integration job runs on every PR. Nginx forwards requests to FastAPI and ERE with isolated sources. | [Test guide](../../../tests/README.md) separates recorded providers, browser checks and opt-in live tests. |
| Kubernetes deployment | Main pushes wait for CI and applicable image releases, then apply [GKE applications](../../../infra/gke-apps/pulumi/README.md). | [API deployment](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49096601185) and [GKE deployment](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49096601190) passed for the same commit. |
| Scaling | API HPA supports one to three replicas. | [Interactive replay](evidence/release-2026-12-12/scaling.html) · [Original observations](evidence/release-2026-12-12/scaling.json). Changing the HPA minimum demonstrated 1 → 2 → 1. This was a controlled scaling test. |
| Monitoring | Pulumi configures queue dispatch delay and API or worker error alerts. | [Alert verification and incident guide](../../../infra/runbooks/gke-alerts.md) distinguishes the initial local permission failure from successful deployment and receipt of a worker error notification. |
| Model training and refresh | CI tests the training pipeline. Relevant changes can trigger Vertex training and a gated GKE refresh. | [Execution records](evidence/release-2026-12-12/README.md) describe the 12-task run and matching deployed manifest. A changed-manifest replacement was tested offline. |
| Authenticated user flows | The hosted browser uses Firebase sign-in and the GKE API. | [Recorded Claim and Discussion](evidence/release-2026-12-12/README.md) include reload checks. The [Discussion receipt](evidence/release-2026-12-12/discussion-summary.json) records all three reports and a partial factual outcome. |

## Reading the evidence

The December 12 scaling and signed-in checks have their own baselines in the [release record](evidence/release-2026-12-12/README.md). The December 13 release at [3c8b4b5b](https://github.com/harelgabainew/AC215_3_Continents/commit/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9) added a bounded metadata credential retry. During that rollout, public health probes returned 503 for about two minutes. The worker's scheduled call recovered on retry. The successful deployment checks describe final readiness, not uninterrupted availability.

Code coverage does not measure general model accuracy. The reranker gate uses development data. ERE supplies in-sample context. A generated report can pass structural validation while semantic evaluation remains open.

## Supporting materials

- [Release and rollback](../../../infra/runbooks/ms5-release-automation.md) · [Uncovered code](UNTESTED_CODE.md)
- [MS2 feedback](MS2_FEEDBACK_REVIEW_2026-12-12.md) · [MS4 review closure](MS4_REVIEW_CLOSURE_2026-12-12.md) · [Safeguards](../../engineering/ms4-review-safeguards.md)
- [Local QA](FINAL_QA_2026-12-12.md) · [Coverage gaps](QA_COVERAGE_GAPS_2026-12-12.md) · [Earlier verification table](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/docs/milestones/ms5/README.md)
- [Application design and sequence diagram](../ms4/application-design/README.md) · [MS4 slides](../ms4/presentation/README.md) · [All milestones](../README.md)

This guide covers repository engineering and its evidence. It does not certify submission of the course video, blog or forms.
