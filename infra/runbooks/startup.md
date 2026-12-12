# Startup runbook

The full local MS4 profile runs Claim, pasted Discussion, recovery, reports and
ERE v3. Follow the [root quickstart](../../README.md#setup-and-installation) for
one-time prerequisites: Docker Desktop/Linux containers, `just`, Jev/FRED keys,
an authorized Vertex project/model and ADC file, and the released reranker files.
Never put credentials in Git, images or browser variables.

```powershell
just ms4-up
just ms4-status
```

The recipe applies `compose.yaml`, `compose.discussion.yaml`, `compose.vertex.yaml`,
`compose.preparation.yaml`, `compose.preparation.vertex.yaml`, then `compose.ms4.yaml`.
The final overlay gives the API and both workers matching preparation, report and
ERE flags, reviewed generation limits, and shadow reranking. Only the two workers
mount ADC, read-only. Jev uses its separate API key.

Startup builds and waits for `api web discussion_worker ere` and their dependencies.
Ingestion must exit successfully before RAG starts. It then starts the Claim polling
worker and verifies its PID 1 command. That worker has no heartbeat healthcheck;
the process check is not proof of model execution. One command performs both
stages, without per-start feature edits. Inspect the underlying Compose commands
with `just --dry-run ms4-up`; they can also run directly without `just`.

| Service | Host address | Expected state |
|---|---|---|
| Web | http://127.0.0.1:5175 | Healthy; Nginx same-origin API proxy |
| API / OpenAPI | http://127.0.0.1:8002/docs | Healthy |
| RAG | http://127.0.0.1:8001/ready | Healthy; reranker available, shadow |
| Chroma | Internal port 8000 only | Healthy |
| ERE | Internal port 8003 only | Healthy on v3 readiness |
| Discussion worker | No host port | Healthy; SQLite heartbeat |
| Claim preparation worker | No host port | Running; no heartbeat contract |
| Ingest | No host port | Exited (0) |

The full profile sets the same ERE v3 flags on the API and workers. A passed factual gate and
one verified FRED series per statement are required. The ERE health check
probes v3 readiness. A successful fit also requires complete FRED history in
the common window. See the [service guide](../../services/ere/README.md) for
the single-predictor v2 and frozen v1 setup.

Claim `/api/v1/preparations/capabilities` should enable preparation, single-claim
recovery and assessment. Discussion `/api/v1/discussions/capabilities` should enable
Discussion, preparation and synthesis. Capability flags do not establish successful
provider calls, eligible ERE fitting or completed numerical checks.

Choose **Open app** from the landing page or open http://127.0.0.1:5175/app.

Use **Claim ? Load example ? Analyze claim**, inspect the live evidence, then
**View assessment**. For **Discussion**, paste a thread or load its example and
follow **Claims & evidence ? Perspectives**. Completed facts survive partial
failures. Unresolved interpretations offer one optional recovery round and can
remain explicitly unresolved when continuing.

Web `/healthz` and API `/api/v1/health` are liveness. API `/api/v1/ready` performs a
small real Jev/RAG/FRED check and may incur provider usage; do not repeatedly call
it as a free container healthcheck. Shadow reranking computes/logs a proposed order
but keeps the returned order. Missing weights are explicitly unavailable.

The local development identity is restricted to loopback. Do not expose these
ports publicly. Cloud uses Firebase identity and an allowlist instead. Daily and
per-job bounds remain enabled by default.

```powershell
just check-ms4-compose
just ms4-logs
just ms4-down
```

The configuration check renders `.env.example` with dummy credentials and checks
the eight services, matching flags, worker-only read-only ADC, shadow mode and
loopback ports. It requires Docker Compose but no daemon or provider calls and
runs in full CI. Stopping retains all named volumes, saved jobs, counters and
model caches; avoid `--volumes` when preserving them.

Plain base Compose / `just up` and older Discussion recipes remain scoped
diagnostics, not the full MS4 startup path. The [ERE guide](../../services/ere/README.md)
describes legacy frozen-profile modes; the full v3 profile needs no frozen bundle.
Cloud deployment is separate: see the [release record](../../docs/milestones/ms4/documents/RELEASE_RECORD.md)
and component Pulumi guides. See [troubleshooting](troubleshooting.md) for failures.
