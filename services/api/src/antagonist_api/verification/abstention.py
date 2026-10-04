# TODO — Milestone 2
# Purpose: Abstention and reason-code handling for claims that cannot be decided.
# Owner: Martin (API/verifier lead, D01); Harel reviews semantics/integration
#
# Tasks:
# - Reason codes pending contract approval: UNRESOLVED_METRIC, UNRESOLVED_PERIOD, UNRESOLVED_AGGREGATION, MISSING_OBSERVATIONS, INCOMPLETE_PERIOD, UNIT_MISMATCH, UNSUPPORTED_TRANSFORM, ZERO_BASELINE, NEGATIVE_BASELINE_UNSUPPORTED, CAUSAL_METHOD_REQUIRED, OUTSIDE_CATALOG (SRS §6.5).
# - Map eligibility (in_scope / ambiguous / out_of_scope / not_verifiable) to verdict-or-null per the SRS matrix.
# - Opinions and causal claims never receive a factual REFUTED (REQ-IN-004).
