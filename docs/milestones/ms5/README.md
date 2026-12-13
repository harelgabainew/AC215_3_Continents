# Engineering submission guide

[Open the app](https://the-antagonist-513806.web.app) · [Run the offline example](../../../demo/offline/README.md) · [System diagrams](../../architecture/system-overview.md) · [Requirements](https://harvard-iacs.github.io/2026-AC215/milestone5/)

The initial December 13 checks used [`6feae85e`](https://github.com/harelgabainew/AC215_3_Continents/tree/6feae85e8d9b00a363018d1102e5d344919fc7c7). The [GKE measurements](evidence/release-2026-12-13/README.md) separate the replica demonstration from a 24-hour sample spanning several releases. The [scale-down investigation](evidence/release-2026-12-13/shutdown-verification.md) traces the 503 and tests the shutdown fix on [`37ebf76f`](https://github.com/harelgabainew/AC215_3_Continents/commit/37ebf76faf97632e88523d30ba63e41cf1295f08).

## What to verify

| Requirement | Implementation | Evidence and limits |
| --- | --- | --- |
| Reproducible local start | [`just up`](../../../demo/offline/README.md) starts the UI, API and worker using bundled examples. | A clean export of `6feae85e` passed `just up`, `just status`, `just smoke` and `just teardown` without a project environment file. Both examples saved reports and an unknown input produced an abstention. |
| Backend tests and coverage | The [CI workflow](../../../.github/workflows/test.yml) requires 70% across API, RAG and ERE. | [All 23 jobs passed](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49105968588). Coverage reached **93.56%** (5,507 of 5,886 lines). Inspect [uncovered modules and functions](evidence/release-2026-12-13/coverage.md). |
| Browser and API integration | Every PR exercises Nginx, FastAPI and ERE with isolated sources, including [documentation-only changes](evidence/release-2026-12-12/documentation-pr-ci.json). | [11 integration and two offline history checks passed](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49105968588/job/151054553360). The [test guide](../../../tests/README.md) identifies opt-in live tests. |
| Kubernetes deployment | Main pushes wait for CI and applicable image releases, then apply [GKE applications](../../../infra/gke-apps/pulumi/README.md). | [Both deployment jobs passed](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49105968627). The [rollout log](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/49105968627/job/151056333534) confirms API, worker, RAG and ERE readiness. |
| Scaling | The API Horizontal Pod Autoscaler (HPA) allows one to three replicas. | The [original 1 → 2 → 1 run](evidence/release-2026-12-13/scaling.md) had one 503. With the shutdown fix, [all 2,248 probes passed across three repeat trials](evidence/release-2026-12-13/shutdown-verification.md), including nine requests to retiring replicas. |
| Latency and cost | Cloud Logging records request durations. Cloud Monitoring samples container resource requests. | [Measured latency](evidence/release-2026-12-13/README.md#measured-latency) separates acceptance from worker time. The [cost estimate](evidence/release-2026-12-13/README.md#estimated-cost) explains pricing and exclusions. |
| Monitoring | Pulumi configures queue dispatch delay and API or worker error alerts. | [Alert verification and incident guide](../../../infra/runbooks/gke-alerts.md) distinguishes the initial local permission failure from successful deployment and receipt of a worker error notification. |
| Model training and refresh | [Relevant changes](../../../.github/workflows/deploy-reranker.yml) trigger Vertex. The [retraining policy](../../../experiments/pam/reranker-vertex-ai/RETRAINING.md) requires a gain of at least 0.02 MRR@5, top-1 accuracy of at least 0.90 and no regression against the confirmed model. | Match the release commit to its [training run](https://github.com/harelgabainew/AC215_3_Continents/actions/workflows/deploy-reranker.yml) and [GKE sync](https://github.com/harelgabainew/AC215_3_Continents/actions/workflows/sync-gke-reranker.yml). The [December 12 run](evidence/release-2026-12-12/README.md#completed-code-triggered-training-and-publication) and [six scores](evidence/release-2026-12-12/training-publication.json) document the earlier positive-gain rule. |
| Authenticated user flows | The hosted browser uses Firebase sign-in and the GKE API. | [Recorded Claim and Discussion](evidence/release-2026-12-12/README.md) include reload checks. The [Discussion receipt](evidence/release-2026-12-12/discussion-summary.json) records all three reports and a partial factual outcome. |

## Reading the evidence

The [December 12 release record](evidence/release-2026-12-12/README.md) identifies the baselines for the signed-in checks and [earlier scaling replay](evidence/release-2026-12-12/scaling.html). The December 13 release at [3c8b4b5b](https://github.com/harelgabainew/AC215_3_Continents/commit/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9) added a bounded metadata credential retry. During that rollout, public health probes returned 503 for about two minutes. The worker's scheduled call recovered on retry. The successful deployment checks establish readiness at the end of a rollout.

Code coverage does not measure general model accuracy. The reranker gate uses development data. ERE supplies in-sample context. A generated report can pass structural validation while semantic evaluation remains open.

## Supporting materials

- [Release and rollback](../../../infra/runbooks/ms5-release-automation.md) · [Current coverage inventory](evidence/release-2026-12-13/coverage.md) · [Earlier coverage](UNTESTED_CODE.md)
- [MS2 feedback](MS2_FEEDBACK_REVIEW_2026-12-12.md) · [MS4 review closure](MS4_REVIEW_CLOSURE_2026-12-12.md) · [Safeguards](../../engineering/ms4-review-safeguards.md)
- [Local QA](FINAL_QA_2026-12-12.md) · [Coverage gaps](QA_COVERAGE_GAPS_2026-12-12.md) · [Earlier verification table](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/docs/milestones/ms5/README.md)
- [Application design and sequence diagram](../ms4/application-design/README.md) · [MS4 slides](../ms4/presentation/README.md) · [All milestones](../README.md)

This guide covers repository engineering and its evidence. It does not certify submission of the course video, blog or forms.
