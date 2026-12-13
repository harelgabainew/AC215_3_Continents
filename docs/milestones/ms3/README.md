# Milestone 3

**Presentation source, November 17:** [MS3 technical progress presentation](presentation/MS3_TECHNICAL_PROGRESS_PRESENTATION.md)
summarizes the MS2-to-MS3 transition, architecture, data, experiments, Jev/ERE
integration, cloud delivery, evaluation and monitoring. It includes slide content,
speaker notes and recorded demo references, with a separate
[Jev/ERE deep dive](presentation/JEV_ERE_MS3_SUMMARY.md). This is a documentation
synthesis of dated evidence, not a new runtime or cloud validation.

**November 11 cloud deployment:** the [cloud deployment evidence](evidence/cloud-deploy-2026-11-11/README.md)
records the Google Cloud `dev` deployment (API, RAG, ERE, Chroma VM, ingest job,
Firebase sign-in and Hosting), live `/ready` and `/analyze` calls, a request traced
in Cloud Logging, and the succeeded Vertex AI ERE pipeline run. The trained MiniLM
reranker is off in the cloud.

**November 12 reranker training:** the [training record](evidence/reranker-vertex-ai-2026-11-12/README.md)
covers six MiniLM reranker runs on Vertex AI (CPU and NVIDIA T4), tracked in W&B,
with screenshots. The weights are not deployed.

**November 6 ERE integration:** Martin's notebook handoff at `6ae860e` now has
[reproducible frozen-data selection](evidence/ere-stage1-2026-11-06/README.md), an
[internal report service](evidence/ere-stage2-2026-11-06/README.md), and
[application/UI integration](evidence/ere-stage3-2026-11-06/README.md). Passed gates
with exact supported metrics can display frozen predictor-selection context.
This is in-sample evidence, with no causal judgment or evaluated forecast.
The [ERE integration plan](ERE_INTEGRATION_PLAN.md) tracks the remaining broader
coverage, held-out evaluation, uncertainty and release acceptance. The November 11
cloud record supersedes that plan's earlier cloud-not-yet-implemented statements.

[Martin's ERE review handoff](ERE_MARTIN_REVIEW.md) is the detailed guide to what
changed, what was preserved, how to reproduce it, and what still needs review.

The [follow-up integration review](evidence/argument-integration-review-2026-11-04/README.md) records the documentation, Docker,
regression/live checks and release review requested after the first integration.


**Argument integration implemented, November 4:** [current flow](../../architecture/argument-verification-flow.md)
and [validation record](evidence/argument-integration-live-2026-11-04/README.md).
The single-person input now extracts/subchecks arguments. ERE and cloud delivery
were unfinished at that November 4 checkpoint; the November 6 and 11 records
above describe the later implemented slices. Earlier plans retain their context.


The [November 4 implementation plan draft](PLAN_ms3_v2.md) translates
[Harel's completed audit](audit/audit-harel.md), the sole MS3 plan review, into
detailed proposed work against the inspected code: required argument extraction, independent subclaim checks,
bounded inference assessment, catalog-wide ERE eligibility, evaluated forecasting,
evidence-preserving explanation, and the cloud training/deployment workflow.

It names existing and proposed files, interfaces, evaluation gates, ownership,
dependencies and a November 4–12 schedule. Jev1.14.0 is now selected for extraction; independent extraction acceptance and ERE methods
retain explicit gates; debate agents remain optional. This is a draft
requested by Harel. His audit is finished; the draft's method choices and
implementation still need the evidence and decisions specified in the plan.

The November 4 [argument decomposition experiment plan](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-2026-11-04/PLAN.md)
develops the extraction and asserted-inference representation using a bounded
ASPIC+-inspired design. Harel deferred further single-claim tuning; its
[working baseline is frozen](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/SINGLE_CLAIM_BASELINE.md).
The [isolated 50-example evaluation](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-2026-11-04/README.md)
now records raw extraction, supplied-span diagnostics and remaining failures. It
does not itself establish production acceptance. The later integration promoted
the selected refined pipeline and has its own evidence above.
The [follow-up experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-v2-2026-11-04/README.md)
adds edge-case evaluation and per-statement Jev schema construction through actual
RAG, with separate development/reserved results and remaining failures.

The [Jev integration proposal](JEV_INTEGRATION_PLAN.md) maps contract, model adapter,
retrieval, orchestration, UI and deployment changes. Its prerequisite
[live FRED handoff test](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-fred-handoff-2026-11-04/README.md)
verified 144 eligible saved schemas with independent arithmetic and offline replay;
this does not enable discussion requests in the application.

Current documentation separates implemented argument/diagnostic integration and
cloud deployment from remaining held-out forecasting, explanation, tracked
MiniLM training and operational acceptance. Use the [documentation map](../../README.md),
[task board](../../PROJECT_TRACKER.md#4-ms3-task-board), [team allocation](../../team/README.md)
and [ERE method decision](ere-method-decision.md). The method record is deliberately
unfilled until actual forecasting decisions and participants are recorded.
Implemented service/stack/pipeline guides now exist; future forecasting evaluation
documents still require their own measured evidence.

Read the [November 3 plan at its audited commit](https://github.com/harelgabainew/AC215_3_Continents/blob/7e1eab07bfe02373d790da2467838245cfef8327/docs/milestones/ms3/PLAN_ms3.md) to follow its original [analysis pipeline](https://github.com/harelgabainew/AC215_3_Continents/blob/7e1eab07bfe02373d790da2467838245cfef8327/services/api/src/antagonist_api/orchestration/analysis_pipeline.py) and [grounding code](https://github.com/harelgabainew/AC215_3_Continents/blob/7e1eab07bfe02373d790da2467838245cfef8327/ml/src/antagonist_ml/inference/grounding.py). The local plan retains the exact bytes used for [Harel’s completed audit](audit/README.md). Both source paths have since been retired.
The [October 23 plan](PLAN.md) remains available as the earlier planning baseline.
No other individual audits are required. The [discussion and decision record](audit/team-discussion.md)
is optional; its use must reflect actual discussions and decisions.

The plan was first published alone in
[f1ca95c](https://github.com/harelgabainew/AC215_3_Continents/commit/f1ca95c980204439a7258d7d0b641edbd41e0105).
That publication is distinct from the later documentation/audit update and from any
future implemented MS3 release.

See the [official MS3 guidelines](https://harvard-iacs.github.io/2026-AC215/milestone3/)
for the course requirements.
