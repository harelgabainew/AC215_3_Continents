# TODO — Milestone 2
# Purpose: HTTP client for FRED series-metadata and observation endpoints.
# Owner: Martin
#
# Tasks:
# - Call FRED series and series/observations endpoints (SRS refs F1, F2).
# - Read FRED_API_KEY from the environment only; never log or record it (REQ-DAT-003, REQ-NFR-002).
# - Bounded, logged retries; fail clearly on missing key or malformed responses (REQ-DAT-006).
# - Preserve raw response bodies for the raw store.
