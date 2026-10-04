# TODO — Milestone 2
# Purpose: Construct and inject runtime dependencies: SeriesRetriever, ClaimGrounder, ObservationStore, QuantitativeVerifier.
# Owner: Martin (API/verifier lead, D01); Harel reviews semantics/integration
#
# Tasks:
# - Retriever and observation store from the pipeline package; grounder from the ml inference loader (SRS §6.3).
# - Check the compatibility envelope (catalog, snapshot, index, embedding, model, verifier versions) before readiness (Guide §4.4, REQ-VER-006).
# - No hidden fixture fallback when a real dependency is missing (REQ-NFR-005).
