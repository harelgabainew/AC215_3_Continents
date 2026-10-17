# Environment setup

Use Docker Desktop with Linux containers for the complete stack and reproducible
checks. The current images use Python 3.13 for the API/ML, Python 3.14 for RAG, and
Node 22.23.3 for the frontend build. Python dependencies use the committed uv locks;
frontend dependencies use `apps/web/package-lock.json` and `npm ci`. See the
component Dockerfiles for exact pinned image versions/digests.

## Complete local stack

From the repository root, put `FRED_API_KEY` in the ignored `.env`, then follow the
[startup runbook](../../infra/runbooks/startup.md). Docker builds and the first
embedding-model download need network access. Live analysis requires FRED access.

## Frontend development

With the backend running, use Node 22 from `apps/web`:

```powershell
npm ci
npm run dev
```

Open http://127.0.0.1:5176. Local `/api` requests proxy to
`http://127.0.0.1:8002`; set server-side `API_PROXY_TARGET` if that address differs.
The production Compose frontend is separately available at
http://127.0.0.1:5175. Do not put FRED keys in frontend environment variables.

```powershell
npm run check
npm run audit:check
npx playwright install chromium
npm run test:browser
```

`npm run check` includes contract drift, formatting, lint, types, unit/render
tests and build. Run the pinned Linux browser image for CI screenshot parity;
see the [frontend guide](../../apps/web/README.md#validation).

Node 24.3.0 on the tested Windows host produced a native libuv shutdown assertion
after Vinext export. Node 22 was validated there. Windows and Linux screenshot
baselines are separate; do not replace one with the other.

For Python changes, use `uv run --project services/api --locked ...` (or the
relevant ML/RAG project) instead of an unrelated global environment. Contract
changes also require [schema and frontend type regeneration](../../packages/contracts/README.md).

Local validation does not replace the planned independent setup rehearsal on
another machine.
