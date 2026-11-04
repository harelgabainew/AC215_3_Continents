# Pam — workstream

**Current workstream · November 4, 2026.** See the [team allocation](README.md)
and [MS3 task board](../PROJECT_TRACKER.md#task-board).

Pam owns the planned cloud training execution, pipeline/deployment configuration,
identities/access, versioned artifact hosting, operational logs and rollback.
Harel and Martin supply model/application code, locked entrypoints, data/artifact
contracts, small smoke inputs and resource expectations. Return actual workflow/run
IDs, endpoint/revision identity, invocation instructions and log access as they exist.

The current local stack already has a separate Chroma server, structured logs and
contract 0.8.0. Cloud training/serving remain planned. Use the
[current runbooks](../../infra/runbooks/README.md) for startup and model restoration;
the October 18 handoff below is historical, including its older topology/version
statements and then-open acceptance. No cloud run or independent acceptance is
created by this documentation update.

## October 18 runtime handoff

`RERANKER_MODE=active` is now the default (`shadow` compares, `off` rolls back).
RAG alone mounts `artifacts/` read-only and loads MiniLM once. The API model paths,
artifact mount and old training Compose jobs are removed; ML's sklearn training
extra is removed. No new service, port or RAG dependency was added.

Weights remain local. Export them before expecting neural ranking; check
`/ready.reranker.available`, mode and policy separately from index readiness.
Active inference waits at most two seconds for its lock, then discloses `busy`
fallback. Load/inference errors preserve retrieval with explicit status.
API/frontend deploy together on contract v0.7.0. The Nginx image pins the fixed
libexpat 2.9.0-r0 package and resumes UID 101 after installation.

See [setup/rollback](../../services/rag_api/README.md#candidate-reranker) and
[local validation](../milestones/ms2/reranker-active.md). Another-machine setup
and your runtime acceptance remain separate work.
