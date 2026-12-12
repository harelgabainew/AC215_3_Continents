# Live release checks - December 12, 2026

Application baseline: main `264d50c4ff7a3aba6c2d477b10849cc89e2aa029`.
These observations precede deployment of the MS5 automation and are not its
post-deploy acceptance receipt.

- [Interactive scaling replay](scaling.html) and [original timeline](scaling.json): API HPA minimum changed from 1 to 2, two
  replicas became ready, then minimum/count were restored to 1. Every recorded
  public health response was HTTP 200. This is controlled replica scaling;
  CPU-load-triggered autoscaling and throughput were not measured.
- [Model synchronizer live baseline](model-sync-baseline.json): confirmed GCS
  publication matched the actually loaded GKE manifest; the script correctly
  returned `already_current` without a restart.
- Authenticated Claim used normal existing Google sign-in at the hosted website.
  Input: "Personal consumption expenditures fell by more than 10 percent from
  March 2020 to April 2020; therefore, industrial production fell from March 2020
  to April 2020." Both factual checks were supported: PCE 13,812.8 -> 12,249.2
  billion dollars (-11.32%); INDPRO 96.392 -> 83.6378. ERE returned 315 monthly
  observations. The generated assessment distinguished two supported facts from
  the unassessed asserted relationship. Session `7e3292c722b1cfa0e00c00ed3fc0fa75`. Reload restored the same saved assessment.
- Authenticated Discussion job `8333fd9a140d621fb5a62c05f4607737` completed all
  14 stages and all three accepted reports. Its honest terminal status is
  `partial`: two supported factual checks, one refutation and one unexecuted
  check needing clarification. The opinion/question remained in the discussion.
  Reload restored the completed reports. The downloadable receipt was saved;
  [compact receipt](discussion-summary.json) preserves status, provenance and
  report identities. `semantic_status: not_evaluated` is preserved.

These bounded checks do not establish general extraction/classification accuracy.
The Discussion check exposed conservative abstention on a numerical endpoint
statement and uncertain classification of an opinion/question; those limitations
remain visible rather than being counted as verified facts.

## Automation release and post-deploy checks

Main `9c6d922a262397992a535ad139666f2d236da3ce` was merged in
[PR #51](https://github.com/harelgabainew/AC215_3_Continents/pull/51).

- [Full main CI](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/48974443238)
  passed all 23 jobs, including API integration, 72 offline training/pipeline
  tests and all ten Pulumi test stacks. [CI receipt](automation-ci.json).
- [Backend coverage](automation-coverage.json) is 5,342/5,733 lines, **93.18%**;
  the enforced minimum is now **70%**. Coverage itself is unchanged from the
  pre-change baseline; this release strengthens enforcement.
- [Documentation/evidence-only PR check](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/48976238399)
  passed at `b86cb8ab`. API integration ran and passed even though backend,
  training and infrastructure suites were skipped by their area filters.
  [Receipt](documentation-pr-ci.json). Later commits on PR #52 add a catalog
  trigger correction; this receipt specifically describes its initial docs-only revision.
- [Automatic GKE deployment](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/48974443310)
  ran on the main push after exact-commit CI. Pulumi and rollout, health,
  authentication-boundary, CORS, RAG and ERE checks passed.
- [Direct cloud observation](gke-after-release.json) confirmed the hosted site
  points to GKE, public health is HTTP 200, and API/worker/RAG/ERE are ready.
  Application images are unchanged by this automation-only release.
- The signed-in Claim and Discussion pages were reloaded after that deployment.
  Both restored the same completed reports, including the explicitly unresolved
  relationship and Discussion check described above.
- [Model-sync workflow](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/48975361411)
  passed through GitHub cloud authentication and checked the actual GKE manifest.
  Its [receipt](model-sync-workflow.json) is `already_current`; it correctly
  avoided an unnecessary restart. This manual smoke proves the no-change path,
  not a new model promotion.

[Workflow metadata](automation-runs.json) preserves trigger, exact SHA and job
outcomes. The completed code-triggered training and publication are recorded
below, separately from the initial application deployment.

## Current-main handoff verification

Main `e659e7400ab33455874db0f0dd5540d7f5dd1864` includes the follow-up
[trigger/documentation correction](https://github.com/harelgabainew/AC215_3_Continents/pull/52)
and [release handoff fix](https://github.com/harelgabainew/AC215_3_Continents/pull/53).
The intervening teammate standby change in PR #50 is preserved.

A service commit followed immediately by another commit exposed an important
release boundary: old deployments stopped as stale, while a diff of only the
latest push could omit their changes. The coordinator now compares against the
last successful GKE release and dispatches missing service deployments on tested
current main. Existing failures still block release.

- [Main CI](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/48980441783)
  passed all 23 jobs. Backend coverage remains 93.18%, with the 70% enforced floor.
- The earlier `f59f80fa` GKE coordinator was deliberately cancelled before
  deployment so the corrected handoff could be exercised. Its current-main
  API/RAG recovery deployments succeeded; the prior superseded runs remain
  historical failed receipts, not permission to deploy old code.
- [Automatic GKE release](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/48980441793)
  selected baseline `9c6d922a`, automatically dispatched API and RAG on `e659e740`,
  waited for their successful deployments/smoke checks, then completed Pulumi and
  GKE smoke checks. The [selected coordinator log](catchup-dispatch-log.txt) and
  [workflow metadata](catchup-runs.json) show dispatch by `github-actions[bot]`.
- [Direct cloud receipt](gke-after-catchup.json) confirms health 200, all four
  deployments ready, the confirmed model loaded, restored HPA bounds, and the
  intended Cloud Run standby/GKE reconciler settings.
- A [scheduled model-sync receipt](scheduled-model-sync.json) independently
  verifies the periodic no-change path. It found the confirmed model already
  loaded and did not restart RAG.

The release regression suite passed 57 focused tests both locally and in the
offline API container; a separate real-Git three-commit check reproduced the
handoff scenario. This concerns deployment coordination, not a change to factual
verification, model-selection thresholds or causal interpretation.

## Completed code-triggered training and publication

The [training workflow](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/48974443336)
was triggered by the main push of `9c6d922a262397992a535ad139666f2d236da3ce`.
It deployed the digest-pinned pipeline through Pulumi and submitted the existing
full Scheduler configuration. Later release-coordination/documentation changes
did not change these training inputs.

- All six CPU/GPU training configurations and all **12 Vertex tasks succeeded**.
  [Workflow receipt](training-run.json) and [Vertex task receipt](training-tasks.json)
  preserve the source commit, job identity, states and timestamps.
- The [quality-gate and publication receipt](training-publication.json) records
  `min_mrr_gain: 0.0`, with a strictly positive gain required for every run.
  All six passed. The selected `cpu-6ep` model scored MRR@5 **0.9160105**, compared
  with its pre-training **0.8807305**, on the existing **762 development queries**.
  This is not held-out semantic acceptance or a comparison with the deployed
  incumbent. No threshold or evaluation labels were changed.
- Publication was **confirmed** for job
  `reranker-9c6d922a2623-48974443336`. The selected weights reproduce the existing
  `cross-encoder-c870529a20a52977` model and manifest
  `44c8d0b344fb5fc5efa329214ce43c824f97e55aaa3f143a25802b32c9fcd004`.
- Completion automatically triggered the
  [GKE model-sync workflow](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/48987218384)
  via `workflow_run` on tested current main `e659e740`. Its
  [receipt](model-sync-after-training.json) is **`already_current`**: it verified
  the confirmed publication and loaded model, correctly avoiding an unnecessary
  restart. No manual sync was needed for this publication.
- The [direct post-training cloud check](gke-after-training.json) confirmed health
  HTTP 200, API/worker/RAG/ERE ready, the published model loaded, the original HPA
  bounds and the intended standby/reconciler settings.

This proves the automatic trigger -> full training -> gate -> confirmed publication
-> GKE verification chain. Because the resulting model was identical, it does
not prove a live replacement with different weights. Changed-manifest rollout,
unconfirmed publications and pointer-race behavior are covered by the offline
release regression tests. The authenticated Discussion limitation and controlled
scaling limits recorded above remain unchanged.
