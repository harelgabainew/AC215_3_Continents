# Phase 6 pinned ERE branch review

Target: Martin's `origin/ERE` at `8787e1dd495e06fa63675d3421c25e0ad60bbc19`.
Comparison base: `e72a3beee47f585a27e2e23b9f06835e6c294a66`. Our integration starts
from the preserved dirty Phase 5 candidate, not merely its committed HEAD.

## Integration decisions

Harel authorized Phase 6 end to end after reviewing the plan. These are the
implementation choices made under that authorization, not inferred team approval.

- Adapt the joint-predictor selection and equation/long-run summary. Preserve the
  legacy single-predictor call signature and report shape. Use a new v3 service
  envelope, additive `ere_model` relationship field and `ere-model-fit-1` record.
- Preserve old v1 frozen and v2 historical readers/routes. Never rewrite or refit
  stored records on read. Unknown new versions fail validation.
- Keep all original premise statement IDs; deduplicate predictor series only.
  Accept up to three distinct predictors in one source's all-of historical link.
  Refuse either/or, predictive, ambiguous/multi-series and same-target structures.
- Independently verify stability and effect arithmetic. Retain the canonical
  numerical report, SHA-256, input identity, transformations, sample, vintage,
  selection diagnostics and units. Avoid the ambiguous visible label 'relevant'.
- Keep existing factual results, relationship gates, evidence-first flow, one
  recovery opportunity, Phase 5 cases and Option A layout. Update only the current
  relationship panel and the supplied statistical context.
- Preserve research snapshots, frozen artifacts, runner, Vertex bundle pipeline,
  buckets and state. D23's resource retirement and `pulumi state delete` advice
  are not executed. A deployment/migration remains a separate reviewed action.
- Keep actual correlation coefficients and causal assessment out of this change;
  the model does not compute either. No fabricated threshold or direction-agreement
  verdict is introduced.

## Compatibility and rollout

`ERE_MODEL_CONTEXT=false` keeps legacy routing. With true, the typed client selects
`/api/v3/relationships/analyze`. All API/worker configuration fingerprints include
this flag. New serialized results carry an optional `ere_model`; v1/v2 fields stay
unchanged and mutually exclusive. Exported schemas, generated types and browser
cross-field guards are updated together. Roll out service capability first, then
API/workers and matching frontend. An older frontend cannot be assumed to understand
new v3 evidence. Saved old reports need no regeneration.

Cloud `modelContext` requires on-demand FRED access. API `ereModelContext` requires
an ERE stack exporting `modelContextEnabled=true`; the same downstream configuration
reaches durable workers. Existing frozen bundle resources remain managed.

## Scope accounting for the pinned diff

The branch touches 143 paths. The table below records the integration disposition
by path; preserving a file does not establish that every proposal in it is correct.
Numerical, contract and consumer behavior is established by the new validation,
not by Martin's historical test counts.

| Path | Disposition |
| --- | --- |
| `.env.example` | Preserve current file; no wholesale branch replacement |
| `.github/workflows/deploy-ere.yml` | Preserve current file; no wholesale branch replacement |
| `.github/workflows/test.yml` | Preserve current file; no wholesale branch replacement |
| `AGENTS.md` | Preserve historical evidence; document current integration separately |
| `CONTRIBUTING.md` | Preserve historical evidence; document current integration separately |
| `Makefile` | Preserve current file; no wholesale branch replacement |
| `README.md` | Preserve historical evidence; document current integration separately |
| `apps/web/README.md` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/api/ere-contract.ts` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/api/generated/analysis_response.ts` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/api/generated/discussion_job.ts` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/app/globals.css` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/features/workspace/ERERelationshipEvidence.tsx` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/tests/discussion.test.mjs` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/tests/e2e/ere-live.spec.mjs` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/tests/e2e/ere.spec.mjs` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/tests/ere-fixtures.mjs` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/tests/ere.test.mjs` | Preserve approved UI; integrate additive guard/panel |
| `apps/web/tests/integration/ere.spec.mjs` | Preserve approved UI; integrate additive guard/panel |
| `artifacts/README.md` | Preserve historical evidence; document current integration separately |
| `compose.discussion.yaml` | Preserve current file; no wholesale branch replacement |
| `compose.yaml` | Preserve current file; no wholesale branch replacement |
| `configs/README.md` | Preserve historical evidence; document current integration separately |
| `configs/ere_pilot.yaml` | Preserve current file; no wholesale branch replacement |
| `data/README.md` | Preserve historical evidence; document current integration separately |
| `docs/PROJECT_GUIDE.md` | Preserve historical evidence; document current integration separately |
| `docs/README.md` | Preserve historical evidence; document current integration separately |
| `docs/architecture/README.md` | Preserve historical evidence; document current integration separately |
| `docs/architecture/argument-verification-flow.md` | Preserve historical evidence; document current integration separately |
| `docs/architecture/claim-verification-flow.md` | Preserve historical evidence; document current integration separately |
| `docs/architecture/compatibility-envelope.md` | Preserve historical evidence; document current integration separately |
| `docs/architecture/contracts.md` | Add v3 sibling contract; regenerate from current schema |
| `docs/architecture/current-technical-architecture.md` | Preserve historical evidence; document current integration separately |
| `docs/architecture/discussion-verification-flow.md` | Preserve historical evidence; document current integration separately |
| `docs/architecture/future/FUT-006-deployment-cicd.md` | Preserve historical evidence; document current integration separately |
| `docs/decisions/D23-on-demand-multivariable-ere.md` | Preserve historical evidence; document current integration separately |
| `docs/decisions/README.md` | Preserve historical evidence; document current integration separately |
| `docs/engineering/environment-setup.md` | Preserve historical evidence; document current integration separately |
| `docs/milestones/ms3/ERE_INTEGRATION_PLAN.md` | Preserve historical evidence; document current integration separately |
| `docs/milestones/ms3/ERE_MARTIN_REVIEW.md` | Preserve historical evidence; document current integration separately |
| `docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md` | Preserve historical evidence; document current integration separately |
| `docs/milestones/ms4/documents/ERE_DYNAMIC_MODELING_PLAN.md` | Preserve historical evidence; document current integration separately |
| `docs/milestones/ms4/documents/ERE_DYNAMIC_MODELING_REVIEW.md` | Preserve historical evidence; document current integration separately |
| `docs/product/README.md` | Preserve historical evidence; document current integration separately |
| `docs/team/ERE_ROUTING_HANDOFF.md` | Preserve historical evidence; document current integration separately |
| `docs/team/MODEL_EVALUATION_MONITORING.md` | Preserve historical evidence; document current integration separately |
| `docs/team/README.md` | Preserve historical evidence; document current integration separately |
| `experiments/pam/reranker-vertex-ai/README.md` | Preserve historical evidence; document current integration separately |
| `infra/README.md` | Preserve historical evidence; document current integration separately |
| `infra/runbooks/credentials.md` | Preserve historical evidence; document current integration separately |
| `infra/runbooks/discussion.md` | Preserve historical evidence; document current integration separately |
| `infra/runbooks/restore.md` | Preserve historical evidence; document current integration separately |
| `infra/runbooks/startup.md` | Preserve historical evidence; document current integration separately |
| `infra/runbooks/troubleshooting.md` | Preserve historical evidence; document current integration separately |
| `justfile` | Preserve current file; no wholesale branch replacement |
| `ml/Dockerfile` | Preserve current file; no wholesale branch replacement |
| `ml/README.md` | Preserve historical evidence; document current integration separately |
| `ml/src/README.md` | Preserve historical evidence; document current integration separately |
| `ml/src/antagonist_ml/ere/__init__.py` | Preserve current file; no wholesale branch replacement |
| `ml/src/antagonist_ml/ere/artifacts.py` | Preserve current file; no wholesale branch replacement |
| `ml/src/antagonist_ml/ere/features.py` | Preserve current file; no wholesale branch replacement |
| `ml/src/antagonist_ml/ere/history.py` | Preserve current file; no wholesale branch replacement |
| `ml/src/antagonist_ml/ere/live.py` | Adapt into separate multivariate module; preserve legacy |
| `ml/src/antagonist_ml/ere/runner.py` | Preserve current file; no wholesale branch replacement |
| `ml/src/antagonist_ml/ere/selection.py` | Adapt joint predictors; preserve legacy signature and output |
| `packages/contracts/README.md` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/schemas/README.md` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/schemas/analysis_response.json` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/schemas/discussion_job.json` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/schemas/ere_request.json` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/schemas/ere_response.json` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/src/README.md` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/src/antagonist_contracts/__init__.py` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/src/antagonist_contracts/argument.py` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/src/antagonist_contracts/ere.py` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/src/antagonist_contracts/ere_mapping.py` | Add v3 sibling contract; regenerate from current schema |
| `packages/contracts/src/antagonist_contracts/models.py` | Add v3 sibling contract; regenerate from current schema |
| `scripts/README.md` | Preserve historical evidence; document current integration separately |
| `scripts/export_contract_schema.py` | Preserve current file; no wholesale branch replacement |
| `scripts/run_backend_coverage.py` | Preserve current file; no wholesale branch replacement |
| `scripts/smoke_argument_ere.py` | Preserve current file; no wholesale branch replacement |
| `scripts/smoke_ere.py` | Preserve current file; no wholesale branch replacement |
| `scripts/test_lanes.py` | Preserve current file; no wholesale branch replacement |
| `services/api/README.md` | Preserve historical evidence; document current integration separately |
| `services/api/pulumi/README.md` | Preserve resources/research; add capability prerequisite only |
| `services/api/pulumi/index.js` | Preserve resources/research; add capability prerequisite only |
| `services/api/src/README.md` | Preserve historical evidence; document current integration separately |
| `services/api/src/antagonist_api/discussion/generation.py` | Adapt versioned service/client path; preserve current consumers |
| `services/api/src/antagonist_api/ere_client.py` | Adapt versioned service/client path; preserve current consumers |
| `services/api/src/antagonist_api/jobs/versioning.py` | Adapt versioned service/client path; preserve current consumers |
| `services/api/src/antagonist_api/orchestration/argument_pipeline.py` | Adapt versioned service/client path; preserve current consumers |
| `services/api/src/antagonist_api/orchestration/ere_adapter.py` | Adapt versioned service/client path; preserve current consumers |
| `services/ere/Dockerfile` | Adapt versioned service/client path; preserve current consumers |
| `services/ere/README.md` | Preserve historical evidence; document current integration separately |
| `services/ere/e2e-local-tester.js` | Adapt versioned service/client path; preserve current consumers |
| `services/ere/pulumi/Pulumi.dev.yaml` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/README.md` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/index.js` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/package-lock.json` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/package.json` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/pipeline.js` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/service.js` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/tester.js` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/tests/index.test.js` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/tests/pipeline.test.js` | Preserve resources/research; add capability prerequisite only |
| `services/ere/pulumi/tests/service.test.js` | Preserve resources/research; add capability prerequisite only |
| `services/ere/src/antagonist_ere/live.py` | Adapt into separate multivariate module; preserve legacy |
| `services/ere/src/antagonist_ere/main.py` | Adapt versioned service/client path; preserve current consumers |
| `services/ere/vertexpipeline/README.md` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/ere_pipeline.yaml` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/ere_pipeline_steps/__init__.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/ere_pipeline_steps/common.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/ere_pipeline_steps/select.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/ere_pipeline_steps/snapshot.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/ere_pipeline_steps/validate.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/pipeline.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/pyproject.toml` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/tests/conftest.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/tests/test_common_edges.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/tests/test_steps.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/tests/test_validate_select_edges.py` | Preserve resources/research; add capability prerequisite only |
| `services/ere/vertexpipeline/uv.lock` | Preserve resources/research; add capability prerequisite only |
| `services/rag_api/README.md` | Preserve historical evidence; document current integration separately |
| `tests/README.md` | Preserve legacy coverage; add current v3 regressions |
| `tests/contracts/test_ere_application.py` | Add v3 sibling contract; regenerate from current schema |
| `tests/contracts/test_ere_contracts.py` | Add v3 sibling contract; regenerate from current schema |
| `tests/ere/conftest.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/ere/test_live_service.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/ere/test_service.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/frontend_integration/api.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/frontend_integration/compose.yaml` | Preserve legacy coverage; add current v3 regressions |
| `tests/frontend_integration/ere_fixture.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/integration/test_argument_ere.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/ml/test_ere_artifacts.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/ml/test_ere_history.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/ml/test_ere_runner.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/ml/test_ere_selection.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/ml/test_ere_service_edges.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/unit/test_discussion_domain.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/unit/test_ere_adapter.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/unit/test_ere_client.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/unit/test_ere_client_edges.py` | Preserve legacy coverage; add current v3 regressions |
| `tests/unit/test_test_lanes.py` | Preserve legacy coverage; add current v3 regressions |
