# Troubleshooting

Start with `docker compose ps -a` and
`docker compose logs --tail 100 chroma ingest rag_api api web`. Review logs locally;
remove credentials or sensitive claim text before sharing them.

| Symptom | Check and recovery |
|---|---|
| Web is healthy, analysis is not ready | Check API `/api/v1/ready`; `/health` only proves process liveness. Verify backend Jev/FRED keys, outbound access, RAG readiness and provider connectivity. |
| First startup waits for ingestion | Check Chroma health and ingestion logs; the encoder download/index build must finish before RAG starts. Compose uses the Chroma server. Embedded local/test storage is a separate mode. |
| Catalog/index/model incompatibility | Compare catalog, encoder, document-policy and artifact identities. Restore a compatible approved model or rebuild the appropriate index using the [recovery guide](restore.md). Retraining is a separate reviewed operation; do not bypass compatibility guards. |
| RAG is ready but reranker is unavailable | Inspect `/ready.reranker.error_type`, the artifact directory and file hashes. Follow [export/setup](../../services/rag_api/README.md#candidate-reranker); default mode is active. A checkpoint directory is required, not a JSON classifier file. |
| Reranker comparison count is lower than request count | Semantic-only/zero-or-one-candidate requests skip scoring; active calls wait at most two seconds for the inference lock, then increment `busy`; shadow calls skip immediately. Check `failed` and logs for inference errors. These counters reset on restart. |
| Browser gets 502/504 | Check API container state, logs and the proxy upstream. Nginx uses Docker DNS with a 10-second cache; allow address refresh after container replacement, then investigate persistent resolver/connectivity errors. |
| Local development cannot reach API | Verify port 8002 and `API_PROXY_TARGET`; port 5176 is the development frontend, 5175 the Compose frontend. |
| Analysis timeout or cancellation | Browser readiness is bounded at 180 seconds and analysis at 330 seconds; API analysis has a 310-second deadline. Inspect dependency logs before retrying. Cancellation stops subsequent work; an in-flight provider request can finish up to its timeout. |
| ERE is unavailable while facts are supported | Confirm `ERE_API_URL=http://ere:8003` on the API, the `ere` Compose profile is running and `FRED_API_KEY` is set (`/api/v2/ready` returns 503 `fred_unconfigured` without it). `busy` means two fits were already running. Inspect `docker compose --profile ere logs ere`. A blank URL intentionally disables ERE. Factual results stay available. |
| ERE reports unsupported or errors | `unsupported` codes describe the data, for example `missing_data` (a FRED gap; gaps are never filled), `unsupported_model_frequency` (daily-only/weekly-only or semiannual pairs) or `singular_design` (the series duplicates a control). `provider_failure`/`acquisition_timeout` are FRED problems; raise `ERE_ACQUISITION_TIMEOUT_SECONDS` below `ERE_TIMEOUT_SECONDS` if fetches are slow. `too_many_predictors` means more than three distinct premise series. Alternative series and either/or premises are not sent at all; do not relabel them to force a result. |
| ERE completed but relationship says Not assessed | The service returned statistical context. The label refers to the speaker's causal inference, which the in-sample fit does not establish. Inspect the fitted window separately from the individual factual verdicts. |
| Contract generation check fails | Follow the [contract update steps](../../packages/contracts/README.md); commit models, schemas and generated frontend types together. |
| Frontend formatting or install failure | Use Node 22, `npm ci`, `npm run format`, then `npm run check` in `apps/web`. Review formatting diffs before committing. |
| Browser screenshot mismatch | Use the pinned Linux Playwright image for CI parity. Inspect the report before intentionally updating references. |
| Frontend render error recovery | Reloading resets the browser workspace; there is no persistence of unsaved analysis state. |
| Dependency/image security gate fails | Read the advisory and update the affected package/image. The documented braces exception expires November 16, 2026; do not broadly suppress new findings. |

A valid abstention or Needs clarification result is not a service failure.
Unsupported wording must not be worked around by substituting fixture evidence.
The [frontend guide](../../apps/web/README.md) distinguishes live features, demos
and backend gaps.
