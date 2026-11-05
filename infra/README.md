# Runtime, containers and runbooks

Component Dockerfiles live beside `apps/web`, `services/api`, `services/rag_api`,
`services/ere` and `ml`; root `compose.yaml` and `Makefile` provide the local runtime/test entry
points. The optional [justfile](../justfile) wraps existing Docker/uv commands,
including `just up`, `just test` and `just smoke`. The frontend is a static export served by unprivileged Nginx, alongside
the analysis API and persistent metadata RAG service.
The optional [ERE service](../services/ere/README.md) serves a read-only frozen
report on the internal network. With `ERE_API_URL` enabled, eligible passed
factual gates receive separate statistical context. It exposes no host port and
does not fit models or need provider credentials at request time.

The selected reranker also has a separate [training job and Dockerfile](../experiments/harel/semantic-grounding-2026-10/TRAINING.md).
It uses its own locked CPU environment, cache and output directory, outside
the default runtime stack. Use `train-reranker`/`test-training`; the retired
selector/verdict Makefile targets have been removed.

- [Startup](runbooks/startup.md): prerequisites, ports and readiness.
- [Troubleshooting](runbooks/troubleshooting.md): observable failures and recovery.
- [Environment setup](../docs/engineering/environment-setup.md): tested runtimes and lock workflows.
- [Runtime architecture](../docs/architecture/ms2-runtime.md): service relationships, volumes and jobs.
- [Tests](../tests/README.md): isolated checks and opt-in live validation.

Structured API/RAG logs, health checks and readiness already exist locally.
Cloud training, deployment, cloud log access and artifact promotion are not
implemented. The [MS3 plan](../docs/milestones/ms3/PLAN_ms3_v2.md) proposes a
Vertex training workflow and a dedicated Cloud Run ERE service; it does not
assume that the whole web/API/RAG/Chroma stack is cloud-hosted.

Pam owns cloud deployment. Harel and Martin share application/model code,
contracts and the executable handoff to Pam. The dated recovery evidence does
not establish a fresh independent full-stack setup rehearsal or cloud deployment.
