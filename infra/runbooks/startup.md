# Startup runbook

This procedure is for local Compose. For the separately deployed cloud topology
and its November 11 evidence, see [cloud operations](../README.md#cloud-operations).
The recorded cloud RAG ran with reranking off; the active MiniLM defaults below
are local.

Run commands from the repository root with Docker Desktop using Linux containers.
Create an ignored root `.env` containing `FRED_API_KEY=your_key_here` and
`JEV_API_KEY=your_jev_key_here`. Builds,
initial model download and live observations require network access. No key is
needed by the browser.

```powershell
docker compose up --build -d
docker compose ps -a
python scripts/smoke_test.py
```

Startup proceeds through healthy Chroma, successful one-off ingestion, ready RAG,
healthy API, then web. Ingestion should exit with code 0; the four persistent
services (Chroma, RAG, API and web) should be healthy. A first index build can
take longer than subsequent starts.

If `just` is installed, `just up` runs Compose with `--wait` and a 600-second
health timeout. This does not replace the full API readiness and smoke checks.

| Service | Host address | Container port |
|---|---|---|
| Chroma | Internal only; no host port | 8000 |
| Canonical frontend | http://127.0.0.1:5175 | 8080 |
| Analysis API / docs | http://127.0.0.1:8002/docs | 8000 |
| RAG / docs | http://127.0.0.1:8001/docs | 8001 |
| Optional ERE report service | Internal only; no host port | 8003 |

For multi-predictor ERE, set `ERE_MODEL_CONTEXT=true`,
`ERE_API_URL=http://ere:8003` and `FRED_API_KEY` in `.env`, then run
`docker compose --profile ere up --build -d`. Use the same flag on API and
workers when running the Discussion configuration. A passed factual gate and
one verified FRED series per statement are required. The ERE health check
probes v3 readiness. A successful fit also requires complete FRED history in
the common window. See the [service guide](../../services/ere/README.md) for
the single-predictor v2 and frozen v1 setup.

The browser uses same-origin `/api` through Nginx. Web `/healthz` and API
`/api/v1/health` are liveness checks. Full API `/api/v1/ready` traverses the
retrieval/FRED/verifier path, so healthy containers alone do not establish live
analysis readiness.

Use **Single claim** for backend analysis. **Discussion · Demo** and
**Screenshot · Demo** are explicit browser demos; there is no fixture/live
environment switch and failures do not activate demo data.

The optional **Discussion · Live** path uses its own durable job API and worker.
It is disabled in the normal stack. Follow the [Discussion runbook](discussion.md)
for the separate Compose override, local owner identity, provider configuration
and evidence requirements; the two existing demo modes remain separate.

The trained MiniLM reranker runs inside RAG, in `active` mode by default.
Follow [export/setup](../../services/rag_api/README.md#candidate-reranker), then
check `/ready.reranker.mode`, `available` and `policy_version`. Missing weights
preserve ordinary retrieval with an explicit fallback; healthy services alone
do not prove reranking is applied. Set `off` to roll back or `shadow` to compare.
The analysis API has no trained artifact settings or mount.

`docker compose down` stops the stack and retains named volumes. Avoid
`--volumes` on the live stack when preserving the Chroma index/model cache.
For problems, use the [troubleshooting runbook](troubleshooting.md).

The Single claim path now extracts arguments with Jev. Readiness makes a small
live Jev/RAG/FRED request; liveness remains local. See the
[current argument flow](../../docs/architecture/argument-verification-flow.md).
