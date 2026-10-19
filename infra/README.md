# Runtime, containers and runbooks

Component Dockerfiles live beside `apps/web`, `services/api`, `services/rag_api`
and `ml`; root `compose.yaml` and `Makefile` provide the local runtime/test entry
points. The frontend is a static export served by unprivileged Nginx, alongside
the analysis API and persistent metadata RAG service.

The selected reranker also has a separate [training job and Dockerfile](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/experiments/harel/semantic-grounding-2026-10/TRAINING.md).
It uses its own locked CPU environment, cache and output directory, outside
the default runtime stack. Use `train-reranker`/`test-training`; the retired
selector/verdict Makefile targets have been removed.

- [Startup](runbooks/startup.md): prerequisites, ports and readiness.
- [Troubleshooting](runbooks/troubleshooting.md): observable failures and recovery.
- [Environment setup](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/engineering/environment-setup.md): tested runtimes and lock workflows.
- [Runtime architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/architecture/ms2-runtime.md): service relationships, volumes and jobs.
- [Tests](../tests/README.md): isolated checks and opt-in live validation.

Pam's runtime workstream and independent setup acceptance remain separate from
these implemented workflows. Cloud hosting, Kubernetes, monitoring and automated
artifact promotion remain future work.
