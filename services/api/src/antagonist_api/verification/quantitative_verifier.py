# TODO — Milestone 2
# Purpose: QuantitativeVerifier: apply the approved numerical policy to a ClaimSpec and its observations.
# Owner: Martin (API/verifier lead, D01); Harel reviews semantics/integration
#
# Tasks:
# - Check preconditions: resolved fields; matching series, geography, period, units, transform, seasonal adjustment, snapshot (SRS §7.1).
# - Execute only operators enabled in configs/verifier_policy.yaml and the catalog (SRS §7.3).
# - Every SUPPORTED/REFUTED result carries a Calculation whose input IDs all exist in the returned evidence (REQ-VER-002).
# - Version the policy; a change regenerates affected labels/tests (REQ-VER-004).
