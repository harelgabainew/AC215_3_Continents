# Pam — workstream

> **TODO — Milestone 2** · WP2, WP8 (runtime)

Virtual environments, dependency locks, Dockerfiles, Compose, networking/mounts, readiness, clean-start documentation, and security/exposure checks. Record what each component owner supplied: commands, paths, ports, readiness criteria.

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
