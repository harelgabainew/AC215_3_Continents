# TODO — Milestone 2
# Purpose: ObservationClient: fetch exact observations from FRED at analysis time (D14). No local store.
# Owner: Martin; Harel reviews · Called by the API once per claim.
#
# Tasks:
# - ObservationClient.observations(claim) -> Observation[] (SRS §6.3).
# - Request only the series and dates the ClaimSpec needs (observation_start/observation_end); no interpolation or approximate retrieval (REQ-VER-001).
# - Record retrieval time and FRED's realtime_start/realtime_end on every observation (REQ-DAT-005).
# - Missing key, network error, timeout, or FRED error -> operational error (503), never a verdict (REQ-VER-005).
# - Point-in-time/vintage requests are out of scope; claims about past vintages are not_verifiable (D14).
# - An optional short-lived in-process cache is allowed; it is not a versioned store and is never persisted.
# - Tests use recorded FRED responses labeled as test fixtures.
