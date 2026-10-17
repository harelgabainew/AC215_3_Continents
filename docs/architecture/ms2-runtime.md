# MS2 runtime topology

The implemented topology is documented in [Containers, connections and startup](current-technical-architecture.md#6-containers-connections-and-startup).
It covers the web, analysis and RAG services; ingestion and training jobs;
Docker ports and mounts; startup order; and the difference between liveness
and full analysis readiness.

See [compose.yaml](../../compose.yaml) for executable configuration and the
[root quickstart](../../README.md#run) for commands. Runtime workstream: Pam.
The canonical web service serves static files on container port 8080, exposed at
`http://127.0.0.1:5175`; local frontend development uses port 5176. Follow the
[startup](../../infra/runbooks/startup.md) and [troubleshooting](../../infra/runbooks/troubleshooting.md)
runbooks. The isolated browser/API test stack is described in the
[frontend guide](../../apps/web/README.md#production-path-smoke-test).

An independent setup rehearsal on another machine remains separate acceptance work.

The RAG container also supports an optional CPU cross-encoder in `off` or `shadow`
mode. It mounts `artifacts/` read-only, loads once, and records alternative rankings
without changing `/search` results or analysis behavior. Only one shadow scoring
call runs at a time; overlapping calls skip it. RAG index readiness remains
independent of optional shadow availability. Inspect `/ready.reranker` explicitly.
See [operation and rollback](../../services/rag_api/README.md#optional-shadow-reranker)
and [integration evidence](../milestones/ms2/reranker-shadow.md).
