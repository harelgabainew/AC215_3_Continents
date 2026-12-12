# Fresh coverage gaps — December 12, 2026

Measured locally from the refreshed API/RAG/ERE test images on base main
`00094b1e746faf21abee816003dd487b24a7db64` plus the uncommitted AI-demo and
container-security changes. This is not a CI or deployed-release receipt.

Backend coverage: 5,361/5,751 lines (93.22%); enforced minimum 70%. Shared
contracts/ML code is included below but excluded from that backend denominator.
The earlier [inventory](UNTESTED_CODE.md) is preserved for its dated main revision.

Provider APIs, real cloud IAM, infrastructure, offline training and independent
semantic accuracy are not established by these runtime coverage percentages.
The [QA report](FINAL_QA_2026-12-12.md) distinguishes those checks.

## Modules with uncovered executable lines

| Module | Covered / executable | Coverage | Uncovered lines |
|---|---:|---:|---:|
| `ml/src/antagonist_ml/inference/model_extraction.py` | 243 / 350 | 69.43% | 107 |
| `services/api/src/antagonist_api/discussion/generation.py` | 406 / 461 | 88.07% | 55 |
| `services/api/src/antagonist_api/preparation/repository.py` | 386 / 437 | 88.33% | 51 |
| `packages/contracts/src/antagonist_contracts/discussion.py` | 318 / 364 | 87.36% | 46 |
| `services/api/src/antagonist_api/preparation/runtime.py` | 146 / 187 | 78.07% | 41 |
| `packages/contracts/src/antagonist_contracts/preparation.py` | 245 / 273 | 89.74% | 28 |
| `services/api/src/antagonist_api/jobs/repository.py` | 368 / 395 | 93.16% | 27 |
| `ml/src/antagonist_ml/ere/live.py` | 104 / 127 | 81.89% | 23 |
| `ml/src/antagonist_ml/inference/preparation.py` | 139 / 160 | 86.88% | 21 |
| `packages/contracts/src/antagonist_contracts/ere_model.py` | 152 / 172 | 88.37% | 20 |
| `packages/contracts/src/antagonist_contracts/argument.py` | 133 / 149 | 89.26% | 16 |
| `ml/src/antagonist_ml/ere/multivariate.py` | 98 / 113 | 86.73% | 15 |
| `packages/contracts/src/antagonist_contracts/ere.py` | 178 / 193 | 92.23% | 15 |
| `services/api/src/antagonist_api/observations.py` | 88 / 102 | 86.27% | 14 |
| `services/api/src/antagonist_api/discussion/engine.py` | 152 / 165 | 92.12% | 13 |
| `services/api/src/antagonist_api/discussion_worker.py` | 177 / 190 | 93.16% | 13 |
| `services/api/src/antagonist_api/jobs/prepared.py` | 97 / 110 | 88.18% | 13 |
| `services/api/src/antagonist_api/routes/preparations.py` | 85 / 98 | 86.73% | 13 |
| `services/api/src/antagonist_api/routes/discussions.py` | 98 / 109 | 89.91% | 11 |
| `services/api/src/antagonist_api/orchestration/grounding_feedback.py` | 38 / 48 | 79.17% | 10 |
| `services/rag_api/prefetch_model.py` | 0 / 10 | 0.00% | 10 |
| `services/api/src/antagonist_api/discussion/recovery.py` | 91 / 100 | 91.00% | 9 |
| `services/api/src/antagonist_api/jobs/validation_budget.py` | 74 / 83 | 89.16% | 9 |
| `services/api/src/antagonist_api/orchestration/argument_pipeline.py` | 139 / 148 | 93.92% | 9 |
| `services/api/src/antagonist_api/orchestration/preparation.py` | 92 / 101 | 91.09% | 9 |
| `ml/src/antagonist_ml/inference/argument_context.py` | 77 / 85 | 90.59% | 8 |
| `services/api/src/antagonist_api/preparation/dispatch.py` | 32 / 40 | 80.00% | 8 |
| `services/api/src/antagonist_api/verification/quantitative_verifier.py` | 127 / 135 | 94.07% | 8 |
| `ml/src/antagonist_ml/inference/argument_prompts.py` | 127 / 134 | 94.78% | 7 |
| `packages/contracts/src/antagonist_contracts/models.py` | 219 / 226 | 96.90% | 7 |
| `services/api/src/antagonist_api/ere_client.py` | 163 / 170 | 95.88% | 7 |
| `services/api/src/antagonist_api/main.py` | 81 / 88 | 92.05% | 7 |
| `services/rag_api/reranker_release.py` | 215 / 222 | 96.85% | 7 |
| `packages/contracts/src/antagonist_contracts/ere_model_mapping.py` | 29 / 35 | 82.86% | 6 |
| `packages/contracts/src/antagonist_contracts/ere_mapping.py` | 54 / 59 | 91.53% | 5 |
| `services/api/src/antagonist_api/jobs/settings.py` | 56 / 61 | 91.80% | 5 |
| `services/api/src/antagonist_api/preparation/evidence_first.py` | 60 / 65 | 92.31% | 5 |
| `ml/src/antagonist_ml/inference/argument_extraction.py` | 64 / 68 | 94.12% | 4 |
| `ml/src/antagonist_ml/inference/time_resolution.py` | 78 / 82 | 95.12% | 4 |
| `services/api/src/antagonist_api/preparation/assessment.py` | 48 / 52 | 92.31% | 4 |
| `services/rag_api/reranker.py` | 163 / 167 | 97.60% | 4 |
| `services/ere/src/antagonist_ere/logger.py` | 65 / 69 | 94.20% | 4 |
| `ml/src/antagonist_ml/inference/check_periods.py` | 78 / 81 | 96.30% | 3 |
| `ml/src/antagonist_ml/inference/jev_questions.py` | 71 / 74 | 95.95% | 3 |
| `packages/contracts/src/antagonist_contracts/assessment.py` | 27 / 30 | 90.00% | 3 |
| `services/api/src/antagonist_api/auth.py` | 97 / 100 | 97.00% | 3 |
| `services/ere/src/antagonist_ere/live.py` | 75 / 78 | 96.15% | 3 |
| `services/ere/src/antagonist_ere/model.py` | 71 / 74 | 95.95% | 3 |
| `packages/contracts/src/antagonist_contracts/analysis_response.py` | 0 / 2 | 0.00% | 2 |
| `packages/contracts/src/antagonist_contracts/analyze_request.py` | 0 / 2 | 0.00% | 2 |
| `packages/contracts/src/antagonist_contracts/cases.py` | 37 / 39 | 94.87% | 2 |
| `packages/contracts/src/antagonist_contracts/claim_spec.py` | 0 / 2 | 0.00% | 2 |
| `packages/contracts/src/antagonist_contracts/observation.py` | 0 / 2 | 0.00% | 2 |
| `packages/contracts/src/antagonist_contracts/series_candidate.py` | 0 / 2 | 0.00% | 2 |
| `packages/contracts/src/antagonist_contracts/verification_result.py` | 0 / 2 | 0.00% | 2 |
| `services/api/src/antagonist_api/bounded_http.py` | 81 / 83 | 97.59% | 2 |
| `services/api/src/antagonist_api/discussion/cases.py` | 73 / 75 | 97.33% | 2 |
| `services/api/src/antagonist_api/discussion/prepared_execution.py` | 71 / 73 | 97.26% | 2 |
| `services/api/src/antagonist_api/extraction/jev_client.py` | 63 / 65 | 96.92% | 2 |
| `services/rag_api/ingest.py` | 29 / 31 | 93.55% | 2 |
| `ml/src/antagonist_ml/catalog.py` | 20 / 21 | 95.24% | 1 |
| `ml/src/antagonist_ml/inference/literal_dates.py` | 82 / 83 | 98.80% | 1 |
| `services/api/src/antagonist_api/discussion/preparation.py` | 25 / 26 | 96.15% | 1 |
| `services/api/src/antagonist_api/orchestration/ere_adapter.py` | 80 / 81 | 98.77% | 1 |
| `services/api/src/antagonist_api/orchestration/ere_recovery.py` | 22 / 23 | 95.65% | 1 |
| `services/api/src/antagonist_api/retrieval.py` | 95 / 96 | 98.96% | 1 |
| `services/rag_api/reranker_documents.py` | 23 / 24 | 95.83% | 1 |

## Functions with no covered executable body line

This uses the coverage executable-line sets and Python AST body ranges. Nested
functions appear separately; partially covered functions are represented in the
module table. Exact missing lines remain in the local JSON/XML coverage artifacts.

- `ml/src/antagonist_ml/inference/model_extraction.py:447` — `_component_decoder` (105 executable body lines).
- `ml/src/antagonist_ml/inference/model_extraction.py:489` — `valid_number` (1 executable body lines).
- `ml/src/antagonist_ml/inference/model_extraction.py:518` — `get` (1 executable body lines).
- `packages/contracts/src/antagonist_contracts/ere.py:228` — `consistent_fit` (10 executable body lines).
- `services/api/src/antagonist_api/discussion/generation.py:344` — `from_env` (3 executable body lines).
- `services/api/src/antagonist_api/discussion_worker.py:54` — `key_for` (1 executable body lines).
- `services/api/src/antagonist_api/preparation/repository.py:659` — `redispatch` (6 executable body lines).
- `services/api/src/antagonist_api/preparation/repository.py:660` — `change` (4 executable body lines).
- `services/api/src/antagonist_api/preparation/runtime.py:34` — `configuration` (13 executable body lines).
- `services/api/src/antagonist_api/preparation/runtime.py:98` — `repository_from_env` (3 executable body lines).
- `services/api/src/antagonist_api/preparation/runtime.py:182` — `finish_call` (1 executable body lines).
- `services/api/src/antagonist_api/preparation/runtime.py:384` — `main` (5 executable body lines).
- `services/api/src/antagonist_api/routes/discussions.py:72` — `store_error` (1 executable body lines).
- `services/api/src/antagonist_api/routes/preparations.py:162` — `cancel` (3 executable body lines).
- `services/ere/src/antagonist_ere/logger.py:71` — `text_fields` (1 executable body lines).
- `services/rag_api/prefetch_model.py:15` — `main` (3 executable body lines).

Reproduce with the three component `scripts/run_backend_coverage.py` commands
and `scripts/combine_backend_coverage.py <coverage-directory> --floor 70`.
Use one source revision for all three images; do not combine mismatched artifacts.
