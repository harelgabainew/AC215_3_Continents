# Untested code inventory

See the [December 13 CI inventory for `6feae85e`](evidence/release-2026-12-13/coverage.md)
for the measured backend and shared code gaps. The [December 12 local inventory](QA_COVERAGE_GAPS_2026-12-12.md) covers a separate candidate.
The measurements below are preserved for their original main revision.

Derived from the existing CI coverage artifacts for main 264d50c4; no new test execution.
Function names below have no covered executable body line. Other modules can have partially tested functions.
Offline training/scientific-only omissions and infrastructure are outside the runtime coverage denominator.

| Module | Covered / executable | Line coverage | Missing lines |
|---|---:|---:|---|
| `ml/src/antagonist_ml/inference/model_extraction.py` | 243 / 350 | 69.43% | 303, 341, 456, 461, 462, 463, 464, 465, 481, 482, 483, 484, 485, 486, 487, 489, 490, 497, 509, 510, 511, 512, 513, 514, 515, 516, 518, 519, 521, 522, 523, 536, 537, 538, 539, 540, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 555, 556, 559, 562, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 595, 596, 601, 602, 604, 605, 610, 611, 612, 613, 614, 615, 616, 617, 622, 625, 629, 632, 633, 634, 635, 636, 637, 638, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 653, 654, 657, 658, 659, 660, 661, 662, 663 |
| `services/api/src/antagonist_api/discussion/generation.py` | 403 / 458 | 87.99% | 240, 281, 290, 299, 308, 311, 340, 341, 342, 356, 372, 379, 384, 385, 386, 387, 388, 389, 390, 391, 392, 396, 397, 398, 399, 400, 404, 407, 436, 437, 438, 439, 440, 441, 443, 444, 445, 446, 447, 448, 452, 454, 487, 488, 514, 515, 539, 540, 564, 565, 627, 628, 674, 675, 676 |
| `services/api/src/antagonist_api/preparation/repository.py` | 386 / 437 | 88.33% | 56, 87, 91, 141, 151, 159, 228, 253, 262, 270, 279, 298, 301, 306, 308, 310, 313, 314, 315, 330, 356, 384, 389, 401, 403, 406, 477, 503, 507, 523, 534, 538, 550, 560, 563, 570, 613, 660, 661, 662, 663, 664, 665, 711, 718, 719, 721, 737, 743, 754, 770 |
| `packages/contracts/src/antagonist_contracts/discussion.py` | 318 / 364 | 87.36% | 55, 56, 58, 60, 61, 63, 65, 67, 86, 88, 90, 92, 94, 104, 105, 106, 108, 110, 117, 162, 164, 166, 169, 174, 176, 178, 186, 192, 248, 250, 252, 282, 285, 289, 291, 296, 301, 307, 314, 319, 323, 329, 375, 378, 398, 403 |
| `services/api/src/antagonist_api/preparation/runtime.py` | 146 / 187 | 78.07% | 35, 36, 37, 38, 40, 41, 47, 48, 49, 51, 74, 77, 95, 99, 100, 107, 119, 183, 211, 217, 218, 229, 230, 231, 232, 233, 278, 297, 353, 354, 355, 356, 357, 366, 367, 385, 386, 387, 388, 389, 393 |
| `packages/contracts/src/antagonist_contracts/preparation.py` | 245 / 273 | 89.74% | 83, 113, 118, 120, 123, 218, 222, 241, 291, 304, 310, 312, 330, 334, 336, 344, 359, 422, 424, 430, 432, 447, 452, 459, 464, 471, 495, 519 |
| `services/api/src/antagonist_api/jobs/repository.py` | 368 / 395 | 93.16% | 56, 58, 75, 91, 95, 236, 237, 239, 240, 271, 281, 282, 297, 301, 322, 333, 365, 409, 411, 412, 424, 425, 428, 443, 448, 492, 495 |
| `ml/src/antagonist_ml/ere/live.py` | 104 / 127 | 81.89% | 39, 48, 51, 53, 55, 74, 76, 84, 98, 101, 138, 140, 142, 155, 159, 160, 161, 162, 171, 172, 178, 184, 188 |
| `ml/src/antagonist_ml/inference/preparation.py` | 139 / 160 | 86.88% | 98, 112, 115, 117, 133, 274, 298, 300, 320, 324, 339, 369, 383, 408, 414, 417, 443, 444, 457, 491, 504 |
| `packages/contracts/src/antagonist_contracts/ere_model.py` | 152 / 172 | 88.37% | 32, 49, 63, 82, 100, 104, 142, 159, 162, 164, 189, 201, 206, 212, 216, 222, 223, 227, 241, 256 |
| `packages/contracts/src/antagonist_contracts/argument.py` | 133 / 149 | 89.26% | 23, 67, 83, 85, 87, 97, 106, 113, 119, 141, 177, 192, 202, 207, 211, 222 |
| `ml/src/antagonist_ml/ere/multivariate.py` | 98 / 113 | 86.73% | 45, 46, 47, 48, 61, 63, 74, 77, 79, 81, 93, 102, 108, 112, 161 |
| `packages/contracts/src/antagonist_contracts/ere.py` | 178 / 193 | 92.23% | 127, 143, 183, 229, 230, 231, 232, 235, 236, 237, 238, 244, 245, 257, 272 |
| `services/api/src/antagonist_api/observations.py` | 88 / 102 | 86.27% | 38, 39, 78, 82, 109, 110, 111, 112, 113, 114, 115, 116, 118, 119 |
| `services/api/src/antagonist_api/discussion/engine.py` | 152 / 165 | 92.12% | 109, 169, 173, 190, 191, 199, 209, 210, 211, 216, 221, 237, 241 |
| `services/api/src/antagonist_api/discussion_worker.py` | 177 / 190 | 93.16% | 55, 89, 91, 145, 146, 147, 154, 159, 167, 168, 210, 211, 232 |
| `services/api/src/antagonist_api/jobs/prepared.py` | 97 / 110 | 88.18% | 30, 32, 37, 41, 45, 49, 57, 63, 66, 67, 120, 123, 125 |
| `services/api/src/antagonist_api/routes/preparations.py` | 85 / 98 | 86.73% | 36, 43, 44, 45, 53, 56, 68, 73, 74, 106, 163, 164, 165 |
| `services/api/src/antagonist_api/routes/discussions.py` | 98 / 109 | 89.91% | 45, 46, 47, 73, 92, 93, 95, 125, 133, 134, 138 |
| `services/api/src/antagonist_api/orchestration/grounding_feedback.py` | 38 / 48 | 79.17% | 45, 47, 53, 57, 63, 66, 67, 68, 69, 73 |
| `services/rag_api/prefetch_model.py` | 0 / 10 | 0.0% | 7, 9, 10, 12, 15, 16, 17, 18, 21, 22 |
| `services/api/src/antagonist_api/discussion/recovery.py` | 91 / 100 | 91.0% | 18, 32, 36, 66, 86, 87, 100, 104, 112 |
| `services/api/src/antagonist_api/jobs/validation_budget.py` | 74 / 83 | 89.16% | 25, 28, 30, 33, 39, 42, 67, 75, 100 |
| `services/api/src/antagonist_api/orchestration/argument_pipeline.py` | 139 / 148 | 93.92% | 120, 179, 180, 200, 215, 216, 254, 255, 257 |
| `services/api/src/antagonist_api/orchestration/preparation.py` | 92 / 101 | 91.09% | 42, 78, 116, 195, 219, 243, 262, 278, 281 |
| `ml/src/antagonist_ml/inference/argument_context.py` | 77 / 85 | 90.59% | 37, 79, 113, 118, 136, 154, 157, 158 |
| `services/api/src/antagonist_api/preparation/dispatch.py` | 32 / 40 | 80.0% | 30, 31, 38, 42, 47, 52, 53, 54 |
| `services/api/src/antagonist_api/verification/quantitative_verifier.py` | 127 / 135 | 94.07% | 29, 56, 60, 63, 81, 83, 91, 272 |
| `ml/src/antagonist_ml/inference/argument_prompts.py` | 127 / 134 | 94.78% | 46, 82, 141, 144, 317, 323, 361 |
| `packages/contracts/src/antagonist_contracts/models.py` | 219 / 226 | 96.9% | 249, 265, 267, 274, 276, 278, 321 |
| `services/api/src/antagonist_api/ere_client.py` | 163 / 170 | 95.88% | 52, 54, 170, 173, 174, 175, 176 |
| `services/api/src/antagonist_api/main.py` | 81 / 88 | 92.05% | 98, 163, 164, 165, 175, 180, 183 |
| `services/rag_api/reranker_release.py` | 215 / 222 | 96.85% | 160, 193, 194, 266, 293, 294, 309 |
| `packages/contracts/src/antagonist_contracts/ere_model_mapping.py` | 29 / 35 | 82.86% | 15, 32, 40, 50, 59, 64 |
| `packages/contracts/src/antagonist_contracts/ere_mapping.py` | 54 / 59 | 91.53% | 45, 51, 54, 98, 106 |
| `services/api/src/antagonist_api/jobs/settings.py` | 56 / 61 | 91.8% | 9, 16, 50, 60, 70 |
| `services/api/src/antagonist_api/preparation/evidence_first.py` | 60 / 65 | 92.31% | 54, 60, 72, 76, 81 |
| `ml/src/antagonist_ml/inference/argument_extraction.py` | 64 / 68 | 94.12% | 16, 20, 51, 53 |
| `ml/src/antagonist_ml/inference/time_resolution.py` | 78 / 82 | 95.12% | 25, 41, 54, 121 |
| `services/api/src/antagonist_api/preparation/assessment.py` | 48 / 52 | 92.31% | 46, 47, 73, 76 |
| `services/rag_api/reranker.py` | 163 / 167 | 97.6% | 49, 74, 76, 80 |
| `services/ere/src/antagonist_ere/logger.py` | 65 / 69 | 94.2% | 73, 99, 102, 111 |
| `ml/src/antagonist_ml/inference/check_periods.py` | 78 / 81 | 96.3% | 41, 76, 78 |
| `ml/src/antagonist_ml/inference/jev_questions.py` | 71 / 74 | 95.95% | 44, 55, 75 |
| `packages/contracts/src/antagonist_contracts/assessment.py` | 27 / 30 | 90.0% | 35, 37, 39 |
| `services/api/src/antagonist_api/auth.py` | 93 / 96 | 96.88% | 80, 81, 127 |
| `services/api/src/antagonist_api/discussion/cases.py` | 62 / 65 | 95.38% | 11, 60, 70 |
| `services/ere/src/antagonist_ere/live.py` | 75 / 78 | 96.15% | 29, 102, 104 |
| `services/ere/src/antagonist_ere/model.py` | 71 / 74 | 95.95% | 69, 95, 96 |
| `packages/contracts/src/antagonist_contracts/analysis_response.py` | 0 / 2 | 0.0% | 2, 4 |
| `packages/contracts/src/antagonist_contracts/analyze_request.py` | 0 / 2 | 0.0% | 2, 4 |
| `packages/contracts/src/antagonist_contracts/cases.py` | 37 / 39 | 94.87% | 50, 52 |
| `packages/contracts/src/antagonist_contracts/claim_spec.py` | 0 / 2 | 0.0% | 2, 4 |
| `packages/contracts/src/antagonist_contracts/observation.py` | 0 / 2 | 0.0% | 2, 4 |
| `packages/contracts/src/antagonist_contracts/series_candidate.py` | 0 / 2 | 0.0% | 2, 4 |
| `packages/contracts/src/antagonist_contracts/verification_result.py` | 0 / 2 | 0.0% | 2, 4 |
| `services/api/src/antagonist_api/bounded_http.py` | 81 / 83 | 97.59% | 43, 111 |
| `services/api/src/antagonist_api/discussion/prepared_execution.py` | 71 / 73 | 97.26% | 47, 48 |
| `services/api/src/antagonist_api/extraction/jev_client.py` | 63 / 65 | 96.92% | 90, 94 |
| `services/rag_api/ingest.py` | 29 / 31 | 93.55% | 58, 59 |
| `ml/src/antagonist_ml/catalog.py` | 20 / 21 | 95.24% | 20 |
| `ml/src/antagonist_ml/inference/literal_dates.py` | 82 / 83 | 98.8% | 115 |
| `services/api/src/antagonist_api/discussion/preparation.py` | 25 / 26 | 96.15% | 50 |
| `services/api/src/antagonist_api/orchestration/ere_adapter.py` | 80 / 81 | 98.77% | 48 |
| `services/api/src/antagonist_api/orchestration/ere_recovery.py` | 22 / 23 | 95.65% | 14 |
| `services/api/src/antagonist_api/retrieval.py` | 95 / 96 | 98.96% | 109 |
| `services/rag_api/reranker_documents.py` | 23 / 24 | 95.83% | 30 |

Functions with no covered body line:

- `ml/src/antagonist_ml/inference/model_extraction.py:447` — `_component_decoder` (105 executable body lines).
- `ml/src/antagonist_ml/inference/model_extraction.py:489` — `valid_number` (1 executable body lines).
- `ml/src/antagonist_ml/inference/model_extraction.py:518` — `get` (1 executable body lines).
- `packages/contracts/src/antagonist_contracts/ere.py:228` — `consistent_fit` (10 executable body lines).
- `services/api/src/antagonist_api/discussion/generation.py:339` — `from_env` (3 executable body lines).
- `services/api/src/antagonist_api/discussion_worker.py:54` — `key_for` (1 executable body lines).
- `services/api/src/antagonist_api/preparation/repository.py:659` — `redispatch` (6 executable body lines).
- `services/api/src/antagonist_api/preparation/repository.py:660` — `change` (4 executable body lines).
- `services/api/src/antagonist_api/preparation/runtime.py:34` — `configuration` (13 executable body lines).
- `services/api/src/antagonist_api/preparation/runtime.py:98` — `repository_from_env` (3 executable body lines).
- `services/api/src/antagonist_api/preparation/runtime.py:384` — `main` (5 executable body lines).
- `services/api/src/antagonist_api/preparation/runtime.py:182` — `finish_call` (1 executable body lines).
- `services/api/src/antagonist_api/routes/discussions.py:72` — `store_error` (1 executable body lines).
- `services/api/src/antagonist_api/routes/preparations.py:162` — `cancel` (3 executable body lines).
- `services/rag_api/prefetch_model.py:15` — `main` (3 executable body lines).
- `services/ere/src/antagonist_ere/logger.py:71` — `text_fields` (1 executable body lines).
