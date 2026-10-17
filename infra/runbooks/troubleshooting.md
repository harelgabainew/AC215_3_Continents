# Troubleshooting

Start with `docker compose ps -a` and
`docker compose logs --tail 100 ingest rag_api api web`. Review logs locally;
remove credentials or sensitive claim text before sharing them.

| Symptom | Check and recovery |
|---|---|
| Web is healthy, analysis is not ready | Check API `/api/v1/ready`; `/health` only proves process liveness. Verify the root FRED key and provider connectivity. |
| First startup waits for ingestion | Inspect ingestion logs; the encoder download/index build must finish before RAG starts. Do not start another writer on the same embedded Chroma store. |
| Catalog/index/model incompatibility | Read the reported version mismatch. Follow the [RAG rebuild instructions](../../services/rag_api/README.md) or retrain the configured model against current metadata/policies. Do not bypass compatibility guards. |
| Missing configured API model | Confirm its host file exists under `artifacts/` and Docker uses `/app/artifacts/.../model.json`. Leave the path empty only when intentionally disabling that optional model. |
| RAG is ready but shadow reranker is unavailable | Inspect `/ready.reranker.error_type`, the artifact directory and file hashes. Follow [export/setup](../../services/rag_api/README.md#optional-shadow-reranker); default mode is off. A checkpoint directory is required, not the API models' JSON path. |
| Shadow comparison count is lower than request count | Semantic-only/zero-or-one-candidate requests skip scoring; overlapping scoring calls increment `busy`. Check `failed` and logs for inference errors. These counters reset on restart. |
| Browser gets 502/504 | Check API container state and logs. After replacing the API container, restart web so Nginx resolves the current service address. |
| Local development cannot reach API | Verify port 8002 and `API_PROXY_TARGET`; port 5176 is the development frontend, 5175 the Compose frontend. |
| Analysis timeout or cancellation | Readiness has a 30-second deadline and analysis 90 seconds, including body reads. Inspect backend health before retrying manually; cancellation does not guarantee server work stopped. |
| Contract generation check fails | Follow the [contract update steps](../../packages/contracts/README.md); commit models, schemas and generated frontend types together. |
| Frontend formatting or install failure | Use Node 22, `npm ci`, `npm run format`, then `npm run check` in `apps/web`. Review formatting diffs before committing. |
| Browser screenshot mismatch | Use the pinned Linux Playwright image for CI parity. Inspect the report before intentionally updating references. |
| Frontend render error recovery | Reloading resets the browser workspace; there is no persistence of unsaved analysis state. |
| Dependency/image security gate fails | Read the advisory and update the affected package/image. The documented braces exception expires November 16, 2026; do not broadly suppress new findings. |

A valid abstention or Needs clarification result is not a service failure.
Unsupported wording must not be worked around by substituting fixture evidence.
The [frontend guide](../../apps/web/README.md) distinguishes live features, demos
and backend gaps.
