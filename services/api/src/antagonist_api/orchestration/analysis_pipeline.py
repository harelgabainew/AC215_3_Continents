# TODO — Milestone 2
# Purpose: Run one single-claim analysis end to end with one consistent Chroma index and one observation retrieval.
# Owner: Martin (API/verifier lead, D01); Harel reviews semantics/integration
#
# Locked MS2 call order (decision D10, docs/decisions/D10-ms2-pipeline-order.md; SRS §6.3):
#   AnalyzeRequest
#     -> raw claim embedding + Chroma retrieval
#     -> SeriesRetriever.retrieve(text, top_k)               -> SeriesCandidate[]
#     -> ClaimGrounder.ground(text, candidates)              -> ClaimSpec
#     -> ObservationClient.observations(claim)               -> Observation[]  (FRED at analysis time, D14)
#     -> QuantitativeVerifier.verify(claim, evidence)        -> ClaimResult
#     -> AnalysisResponse
#
# Tasks:
# - Abstain with reasons when grounding leaves required fields unresolved (REQ-IN-003, REQ-IN-004).
# - Record run ID, stage durations, versions, and outcome (REQ-NFR-006, REQ-OPS-005).
# - Report which grounding implementation answered: rule baseline, trained model, or fixture (REQ-GRD-003).
# - Technical failures surface as errors, never as REFUTED (REQ-VER-005).
