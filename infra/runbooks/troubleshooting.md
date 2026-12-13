# Troubleshooting

Start with `just status` and `just logs` for offline fixtures or `just status live` and `just logs live` for local provider calls. Inspect logs privately. Record a request ID and reason code without tokens or submitted text.

| Symptom | Check and recovery |
| --- | --- |
| A new headline cannot be analyzed | Check the startup mode. [Offline examples](../../demo/offline/README.md) cover recorded inputs. [Live mode](startup.md) needs provider access and model files. |
| The site loads but the API fails | Check `/api/v1/health`, authenticated readiness and the API origin. A healthy process alone cannot establish provider access. |
| Sign-in works but a saved link fails | Check the current account, API origin and retention. The browser index and private job store have different lifetimes. See [History](../../apps/web/README.md#request-history). |
| Submission receives HTTP 429 | Read the reason code and retry hint. Check account or IP limits, open jobs, shared admission and provider budgets separately. [Admission guide](../../docs/architecture/discussion-preparation-flow.md#admission-errors-and-daily-limits) |
| A report is incomplete | Inspect saved stage results, provider errors, outstanding review and allowed recovery actions before submitting again. [Job guide](../../services/api/src/antagonist_api/jobs/README.md) |
| A GKE worker alert arrives | Compare worker and gateway logs, the next scheduled sweep and affected jobs. [Alert triage](gke-alerts.md#triage-a-scheduled-reconciliation-error) |
| First startup waits for ingestion | Check Chroma health and ingestion logs; the encoder download/index build must finish before RAG starts. Compose uses the Chroma server. Embedded local/test storage is a separate mode. |
| Catalog/index/model incompatibility | Compare catalog, encoder, document-policy and artifact identities. Restore a compatible approved model or rebuild the appropriate index using the [recovery guide](restore.md). Retraining is a separate reviewed operation; do not bypass compatibility guards. |
| RAG is ready but reranker is unavailable | Inspect `/ready.reranker.error_type`, the artifact directory and file hashes. Follow [export/setup](../../services/rag_api/README.md#candidate-reranker); default mode is active. A checkpoint directory is required, not a JSON classifier file. |
| Reranker comparison count is lower than request count | Semantic-only/zero-or-one-candidate requests skip scoring; active calls wait at most two seconds for the inference lock, then increment `busy`; shadow calls skip immediately. Check `failed` and logs for inference errors. These counters reset on restart. |
| Browser gets 502/504 | Check API container state, logs and the proxy upstream. Nginx uses Docker DNS with a 10-second cache; allow address refresh after container replacement, then investigate persistent resolver/connectivity errors. |
| Local development cannot reach API | Verify port 8002 and `API_PROXY_TARGET`; port 5176 is the development frontend, 5175 the Compose frontend. |
| ERE is unavailable | Verify `ERE_API_URL` and the selected profile. V3 needs FRED history over a common window. V1 requires a compatible frozen bundle. [ERE profiles](../../services/ere/README.md) |
| ERE completed but relationship says Not assessed | The service returned statistical context. The label refers to the speaker's causal inference, which the in-sample report does not establish. Inspect the fitted window and limitations separately from the individual factual verdicts. |
| Contract generation check fails | Follow the [contract update steps](../../packages/contracts/README.md); commit models, schemas and generated frontend types together. |
| Frontend formatting or install failure | Use Node 22, `npm ci`, `npm run format`, then `npm run check` in `apps/web`. Review formatting diffs before committing. |
| Browser screenshot mismatch | Use the pinned Linux Playwright image for CI parity. Inspect the report before intentionally updating references. |

A valid abstention or request for clarification can reflect insufficient evidence. Inspect the [proposed interpretation](../../docs/architecture/claim-preparation-flow.md) before treating a disputed answer as an outage.
