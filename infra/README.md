# Runtime, containers and runbooks

Component Dockerfiles live beside `apps/web`, `services/api`, `services/rag_api`
and `ml`; root `compose.yaml` and `Makefile` provide the local runtime/test entry
points. The frontend is a static export served by unprivileged Nginx, alongside
the analysis API and persistent metadata RAG service.

- [Startup](runbooks/startup.md): prerequisites, ports and readiness.
- [Troubleshooting](runbooks/troubleshooting.md): observable failures and recovery.
- [Environment setup](../docs/engineering/environment-setup.md): tested runtimes and lock workflows.
- [Runtime architecture](../docs/architecture/ms2-runtime.md): service relationships, volumes and jobs.
- [Tests](../tests/README.md): isolated checks and opt-in live validation.

Pam's runtime workstream and independent setup acceptance remain separate from
these implemented workflows. Cloud hosting, Kubernetes, monitoring and automated
artifact promotion remain future work.
