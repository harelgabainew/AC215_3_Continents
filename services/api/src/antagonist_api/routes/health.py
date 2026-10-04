# TODO — Milestone 2
# Purpose: Liveness and readiness endpoints.
# Owner: Martin (API/verifier lead, D01); Harel reviews semantics/integration; Pam consumes these for Compose healthchecks
#
# Tasks:
# - GET /api/v1/health: process liveness only, not a guarantee of available evidence.
# - GET /api/v1/ready: real-analysis readiness with a reason when false; 503 when not ready (REQ-API-002, REQ-OPS-003).
# - A running fixture/API process alone must not report real-analysis readiness.
