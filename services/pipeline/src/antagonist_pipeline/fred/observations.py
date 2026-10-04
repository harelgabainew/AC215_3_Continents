# TODO — Milestone 2
# Purpose: ObservationStore: exact lookup of versioned observations.
# Owner: Martin; Harel reviews
#
# Tasks:
# - ObservationStore.observations(claim, snapshot_id) -> Observation[] (SRS §6.3).
# - Exact key lookup by series + period + snapshot; no interpolation or approximate retrieval (REQ-VER-001).
# - Historical-vintage claims require vintage provenance (REQ-DAT-005).
