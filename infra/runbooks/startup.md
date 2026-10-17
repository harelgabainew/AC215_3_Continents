# Startup runbook

Run commands from the repository root with Docker Desktop using Linux containers.
Create an ignored root `.env` containing `FRED_API_KEY=your_key_here`. Builds,
initial model download and live observations require network access. No key is
needed by the browser.

```powershell
docker compose up --build -d
docker compose ps -a
python scripts/smoke_test.py
```

Startup proceeds through successful ingestion, ready RAG, healthy API, then web.
Ingestion should exit with code 0; the three runtime services should be healthy.
A first index build can take longer than subsequent starts.

| Service | Host address | Container port |
|---|---|---|
| Canonical frontend | http://127.0.0.1:5175 | 8080 |
| Analysis API / docs | http://127.0.0.1:8002/docs | 8000 |
| RAG / docs | http://127.0.0.1:8001/docs | 8001 |

The browser uses same-origin `/api` through Nginx. Web `/healthz` and API
`/api/v1/health` are liveness checks. Full API `/api/v1/ready` traverses the
retrieval/FRED/verifier path, so healthy containers alone do not establish live
analysis readiness.

Use **Single claim** for backend analysis. **Discussion · Demo** and
**Screenshot · Demo** are explicit browser demos; there is no fixture/live
environment switch and failures do not activate demo data.

Optional analysis-API model paths are empty by default. Follow the
[root model instructions](../../README.md#train-and-enable-the-verdict-model)
to train and enable them. A configured missing/incompatible artifact fails
readiness. The separate RAG reranker defaults to `RERANKER_MODE=off`;
its optional shadow artifact may be unavailable while ordinary retrieval stays
ready. Check `/ready.reranker.available` when enabling it. Follow the
[reranker setup and rollback](../../services/rag_api/README.md#optional-shadow-reranker).

`docker compose down` stops the stack and retains named volumes. Avoid
`--volumes` on the live stack when preserving the Chroma index/model cache.
For problems, use the [troubleshooting runbook](troubleshooting.md).
