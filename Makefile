# TODO — Milestone 2
# Purpose: Documented root shortcuts; make run is the target one-command start.
# Owner: Pam
#
# Pam's MS2 responsibilities (Guide §9.1, REQ-OPS-001–004):
# - Python virtual environments
# - dependency reproducibility (real uv/npm lockfiles, generated not invented)
# - Docker images
# - Docker Compose
# - service networking
# - volumes
# - Chroma persistence
# - environment variables
# - one-command startup
# - troubleshooting/runbooks
#
# Tasks:
# - run: build/start the selected mode via compose.yaml after documented prerequisites (FRED credentials for pipeline and API, model artifact location; D14).
# - test: run root test suites (unit, contracts, integration, smoke).
# - smoke: run scripts/smoke_test.py against a running stack.
# - Not implemented; must not fall back to fixture output when real mode is selected.
