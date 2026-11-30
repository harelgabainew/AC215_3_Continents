# Claim and argument verification

The current flow is documented in [Argument verification](argument-verification-flow.md):
one person's submission → Jev statements/context/links → per-claim RAG and typed
schema → FRED observations → deterministic results → separate factual gates →
optional, separately displayed ERE statistical context for matching passed gates.

The [MS2 single-claim walkthrough](ms2-claim-verification-flow.md) is retained as a
historical explanation of the retired regex grounding path and its original test
results. Calendar validation and numerical verification remain in the application;
the old text grounder does not. ERE adds in-sample predictor-selection context,
fitted on demand for the grounded premise and conclusion series. Relationship validity and causation
remain unassessed, and service failure cannot change a factual verdict. See the
[current argument flow](argument-verification-flow.md#ere-eligibility-and-interpretation).
