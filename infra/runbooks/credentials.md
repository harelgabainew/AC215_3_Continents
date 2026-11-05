# Credentials and local configuration

## FRED API key

Each teammate uses their own key. The key is needed for live observation requests
and explicit metadata refresh, not for offline tests or ingestion of the committed
metadata snapshot.

1. Open the [official FRED API-key instructions](https://fred.stlouisfed.org/docs/api/api_key.html).
2. Click **Request or view your API keys**. Sign in to your FRED account, or create
   an account and complete the provider's required verification.
3. On the API-key page, request a key for this application. Complete the application
   description and any terms the provider presents, then submit the request.
4. Copy the issued key privately. Do not put it in a screenshot, slide or chat.
5. From a new repository checkout, run `Copy-Item .env.example .env`. If `.env`
   already exists, edit it instead of replacing it.
6. Set `FRED_API_KEY=your_issued_key` in the repository-root `.env`. The placeholder
   is not a usable key. Keep this file untracked.
7. Start with `docker compose up --build -d`. If changing a running API's key, use
   `docker compose up -d api`. Nginx uses Docker DNS with a 10-second cache; allow
   address refresh and check proxy/API health if requests still fail.
8. Check `http://127.0.0.1:8002/api/v1/ready`, then submit the documented claim
   through the frontend. A successful health probe alone does not prove FRED access.

The official instructions require login before requesting/viewing keys and ask
application users to use their own keys. Provider screens can change; the linked
API-key page is the starting point. Account creation and key issuance are manual
steps; no credentials are distributed with this repository.

## Environment variables

The tracked [root template](../../.env.example) lists the current runtime inputs:

| Variable | Required / default | Consumer |
|---|---|---|
| `FRED_API_KEY` | Required for live analysis; no default | Analysis API only |
| `JEV_API_KEY` | Required for structured argument extraction; no regex fallback | Analysis API only |
| `RERANKER_MODE` | `active`; alternatives `shadow` or `off` | RAG API |
| `RERANKER_MODEL_PATH` | `/app/artifacts/series-reranker-v1` | RAG API; path inside container |

The analysis API's `RAG_API_URL` is supplied by Compose as `http://rag_api:8001`.
The browser uses its same-origin `/api` proxy and receives no provider key.
Reranker settings are configuration, not secrets.

These are the implemented local-runtime inputs. The
[MS3 plan](../../docs/milestones/ms3/PLAN_ms3_v2.md) adds provider and cloud
authentication decisions; their environment names and invocation procedures
are not implemented yet. Keep those credentials server-side when added.

## Model access and downloads

- The private selected MiniLM release requires GitHub repository access. Run
  `gh auth login` locally if needed, then use the
  [download and checksum instructions](../../docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).
  GitHub CLI authentication is used on the host; do not pass its token into Compose.
- The frozen embedding model downloads during initial ingestion. The current
  runtime has no configured Hugging Face token variable. If upstream access policy
  changes, resolve it explicitly rather than adding a secret to an image.
- No OpenAI, Anthropic or other LLM API key is used. Offline training uses public
  pretrained checkpoints and has its own cache, not FRED credentials.

## How credentials stay outside images

`.gitignore` excludes `.env` files and `.dockerignore` excludes them from build
contexts. Dockerfiles do not copy `.env` or pass FRED keys as build arguments.
Compose injects `FRED_API_KEY` into the API at runtime. It is not injected into RAG,
ingestion, frontend or offline test containers. Runtime administrators can inspect
container environments, so do not share expanded Compose configuration or raw
container inspection output that includes environment values.

Keep secrets out of Git, frontend variables, command-line URLs, screenshots and
shared logs. The explicit metadata-refresh command loads `.env` on the host.
If a key is exposed, revoke/replace it with FRED and review where it was published.
A dedicated sentinel-secret rehearsal remains unrecorded; these configuration
checks do not claim an audit of every historical image, log or artifact.

Pam: provision `JEV_API_KEY` as a backend secret beside the FRED key and allow
outbound `https://api.typesafe.ai`. Confirm the pinned Jev model and monitor
per-argument latency, token usage and errors. Never place either key in browser
build variables. API/frontend contract 0.10.0 must deploy together. The internal
ERE report service receives no Jev/FRED credentials: it reads a mounted verified
bundle. Explicit offline history acquisition uses the FRED key. Set the API's
`ERE_API_URL` to its internal address to enable compatible diagnostics; cloud
identity, access control, artifact hosting and deployment remain Pam's follow-up.
