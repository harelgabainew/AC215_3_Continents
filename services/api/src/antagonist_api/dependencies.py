# TODO — Milestone 2
# Purpose: Construct and inject runtime dependencies: RAG API client, ClaimGrounder, QuantitativeVerifier.
# Owner: Martin (API/verifier lead, D01); Harel reviews semantics/integration
#
# Tasks:
# - HTTP client for the RAG API (services/rag_api): POST /search for candidates, GET /data for observations; grounder from the ml inference loader (SRS §6.3).
# - Check the compatibility envelope (catalog, index, embedding, model, verifier versions) and RAG API reachability before readiness (Guide §4.4, REQ-VER-006).
# - No hidden fixture fallback when a real dependency is missing (REQ-NFR-005).
