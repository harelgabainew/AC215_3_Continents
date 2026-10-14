# TODO — Milestone 2
# Purpose: Convert raw FRED responses into normalized metadata records and analysis-time Observation records.
# Owner: Martin
#
# Tasks:
# - Metadata: keep series ID, title, notes, units, frequency, seasonal adjustment, provider.
# - Observations: FRED's "." means missing; keep it missing, never zero (REQ-DAT-005).
# - Each Observation keeps series ID, period, value/null, units, provider, retrieval time, realtime_start/realtime_end (REQ-DAT-005, D14).
# - Explicit transformation identities and parameters.
