# TODO — Milestone 2
# Purpose: Integration test for retrieval -> grounding -> observations -> verifier.
# Owner: Martin (API/verifier lead, D01); Harel reviews
#
# Comments only; contains no tests yet, so pytest collects nothing from this file.
#
# Tasks:
# - Grounding artifact loads outside notebooks and produces a valid ClaimSpec or unresolved fields (AT-05).
# - Missing key/index/model and failed provider produce distinct operational errors, not verdicts (AT-09).
# - Incompatible snapshot/index/model combinations fail readiness (AT-11).
