# Pam — workstream

> **TODO — Milestone 2** · WP2, WP8 (runtime)

Virtual environments, dependency locks, Dockerfiles, Compose, networking/mounts, readiness, clean-start documentation, and security/exposure checks. Record what each component owner supplied: commands, paths, ports, readiness criteria.

## October 17 reranker runtime handoff

RAG now has optional `RERANKER_MODE=off|shadow` and `RERANKER_MODEL_PATH` settings
and a read-only `artifacts/` mount. No new service, port or runtime dependency was
added. Weights are not in Git: reproduce/export the checkpoint before enabling
shadow mode, then recreate RAG. Check `/ready.reranker.available` separately from
index readiness. One CPU scoring call runs at a time; busy calls skip scoring.

See [setup and rollback](../../services/rag_api/README.md#optional-shadow-reranker)
and [local validation](../milestones/ms2/reranker-shadow.md). The actual checkpoint
passed networking-disabled CPU tests, but another-machine rehearsal and your
runtime acceptance are still separate work.
