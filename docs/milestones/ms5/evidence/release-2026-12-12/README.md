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
outcomes. The full code-triggered training run is tracked separately; a running
pipeline is not a completed training/publication acceptance result.
