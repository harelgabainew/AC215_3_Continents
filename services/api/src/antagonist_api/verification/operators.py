# TODO — Milestone 2
# Purpose: Definitions of supported comparison operators.
# Owner: Martin (API/verifier lead, D01); Harel reviews semantics/integration
#
# Tasks:
# - MS2 initial set on two exact periods a, b: higher (b > a), lower (b < a), unchanged (b = a, where exactness is claimed) (SRS §7.2).
# - Gated extensions, each enabled only with tests: absolute change, relative % change (positive baseline only), rounding tolerance, annual mean (SRS §7.3).
# - Exact decimal arithmetic; never replace a denominator with abs(a).
# - Derived inflation is not a default synonym for a price index.
