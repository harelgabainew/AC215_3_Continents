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

## Python environment boundaries and training

Use the component projects: `services/api`, `services/rag_api`, `ml`, and
`experiments/harel/semantic-grounding-2026-10` for the selected reranker's CPU
training. Each has its own checked-in `uv.lock`; use `uv sync --project <path>
--locked` or `uv run --project <path> --locked ...`. The empty root
`pyproject.toml` placeholder was removed. There is no root installation or
single shared environment: the API/ML/training use Python 3.13, while RAG uses
Python 3.14. Contracts are a library locked by consuming projects, not another
runtime service. The frontend uses npm and its own lockfile.

The [training guide](../../experiments/harel/semantic-grounding-2026-10/TRAINING.md)
covers pinned upstream revisions, the CPU container, output mounts, offline
execution, a short real training smoke run and full training. Training stays
outside the default application stack. The dedicated Dockerfile ignore file
allows only its required inputs; the application build still excludes
experiments, credentials, caches and model outputs.

Git attributes preserve frozen training JSONL bytes and explicitly mark PNG
snapshots/WOFF2 fonts as binary. These override the frontend text rule so a new
checkout stays clean without normalizing binary bytes. Asset content is unchanged.
