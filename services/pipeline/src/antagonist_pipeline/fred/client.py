# TODO — Milestone 2
# Purpose: HTTP client for FRED series-metadata and observation endpoints.
# Owner: Martin
#
# Tasks:
# - Call FRED series endpoints for metadata ingestion and series/observations at analysis time (SRS refs F1, F2; D14).
# - Read FRED_API_KEY from the environment only; never log or record it (REQ-DAT-003, REQ-NFR-002).
# - Bounded, logged retries and timeouts; respect FRED rate limits; fail clearly on missing key or malformed responses (REQ-DAT-006).
# - Preserve raw metadata response bodies for the raw store; observation responses are not persisted.
