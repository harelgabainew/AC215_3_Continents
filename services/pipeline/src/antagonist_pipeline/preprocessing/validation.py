# TODO — Milestone 2
# Purpose: Validation checks on raw and normalized metadata before publication, and on FRED observation responses.
# Owner: Martin; Pam reviews failure behavior
#
# Tasks:
# - Metadata: schema, completeness, unit/frequency consistency, and count checks (REQ-DAT-006).
# - Observation responses: schema, date/unit checks; malformed responses are operational errors.
# - Fail clearly; a failed metadata check fails the ingestion run (REQ-NFR-005).
