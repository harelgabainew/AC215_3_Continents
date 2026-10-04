# infra — runtime, containers, runbooks

> **TODO — Milestone 2** · Owner: Pam · Tracker: MS2-005 – MS2-008, MS2-025, MS2-029 · SRS: REQ-OPS-001–005, REQ-NFR-001/002

Pam's deployment material. Component Dockerfiles live next to each component (`apps/web`, `services/api`, `services/pipeline`, `ml`); `compose.yaml` and `Makefile` are at the repo root; runbooks are in `runbooks/`.

Pam's MS2 responsibilities (Guide §9.1, REQ-OPS-001–004):
- Python virtual environments
- dependency reproducibility (real uv/npm lockfiles, generated not invented)
- Docker images
- Docker Compose
- service networking
- volumes
- Chroma persistence
- environment variables
- one-command startup
- troubleshooting/runbooks

Do not build or run containers until the components have real commands.

**Future milestone:** cloud deployment, IaC, Kubernetes, monitoring, artifact promotion/rollback (FUT-006, REQ-OPS-009, REQ-NFR-011). Add these subdirectories only when the work exists.
