# Local runtime topology, retained from MS2

The default local stack has four long-running services: Chroma, RAG, analysis
API and web. A one-off ingestion job uses the RAG image. Compose starts
**Chroma healthy → ingestion succeeds → RAG healthy → API healthy → web**.
See [compose.yaml](../../compose.yaml) and the
[current architecture](current-technical-architecture.md).

Chroma owns the named `chroma` volume mounted at `/data`; it has no host port.
Ingestion and RAG connect through `CHROMA_URL=http://chroma:8000`. An embedded
Chroma client remains available for isolated/local use when that setting is
absent; it is not the Compose deployment.

The canonical web service serves static files on container port 8080, exposed at
`http://127.0.0.1:5175`; local frontend development uses port 5176. Nginx proxies
`/api/` to the analysis API. API liveness does not prove Jev/RAG/FRED readiness: the
separate `/api/v1/ready` probe performs a real small analysis using backend
Jev/FRED credentials. No extraction fallback is enabled when Jev is unavailable.

Follow the [root setup](../../README.md#setup-and-installation),
[startup](../../infra/runbooks/startup.md), [restore](../../infra/runbooks/restore.md)
and [troubleshooting](../../infra/runbooks/troubleshooting.md) instructions.
The isolated browser/API/ERE check uses test sources and a synthetic report and is described in the
[frontend guide](../../apps/web/README.md#production-path-smoke-test).

RAG loads MiniLM once from a read-only artifact mount. Default `active` mode
reorders candidates; `shadow` compares and `off` rolls back. A two-second lock
wait bounds active contention; missing weights/errors preserve retrieval with
explicit status. Index readiness and model availability remain distinct.
The API has no selector/verdict artifact mount. See [reranker operation](../../services/rag_api/README.md#candidate-reranker)
and [recorded validation](../milestones/ms2/reranker-active.md).

The optional `ere` Compose profile adds a fifth long-running service on internal
port 8003, with no host port or provider credentials. It mounts a verified
selection bundle read-only. API `ERE_API_URL=http://ere:8003` enables report
attachment after passed factual gates and exact metric mapping; a blank URL
keeps ERE disabled. All links share a ten-second budget within the analysis
deadline, and optional-service failures preserve factual results. ERE readiness
validates its artifact; API readiness remains a factual path check. See the
[ERE service guide](../../services/ere/README.md).

This guide describes local Compose, not the cloud topology. The
[November 11 cloud evidence](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records Cloud Run API/RAG/ERE, a Chroma VM, a completed ingestion job, Firebase
Hosting/sign-in and a successful Vertex ERE bundle pipeline under Pam's cloud
workstream. Cloud RAG uses `RERANKER_MODE=off`, unlike local active mode.
W&B/Vertex MiniLM training and held-out forecasting remain open; see
[current cloud architecture](current-technical-architecture.md#cloud-deployment).
