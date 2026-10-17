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
