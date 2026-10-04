# TODO — Milestone 2
# Purpose: Unit tests for the deterministic verifier and operators.
# Owner: Martin (API/verifier lead, D01); Harel reviews
#
# Comments only; contains no tests yet, so pytest collects nothing from this file.
#
# Tasks:
# - Endpoint predicates higher/lower/unchanged on synthetic, clearly labeled values (SRS §7.2).
# - Period order, monthly vs annual ambiguity, missing periods, percentage points vs percent, rounding, zero/negative baselines (AT-10).
# - Disabled operators abstain with a reason code instead of computing.
# - Calculation evidence IDs always resolve to returned observations (REQ-VER-002).
