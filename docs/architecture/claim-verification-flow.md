# Claim and argument verification

The current flow is documented in [Argument verification](argument-verification-flow.md):
one person's submission → Jev statements/context/links → per-claim RAG and typed
schema → FRED observations → deterministic results → separate factual gates.

The [MS2 single-claim walkthrough](ms2-claim-verification-flow.md) is retained as a
historical explanation of the retired regex grounding path and its original test
results. Calendar validation and numerical verification remain in the application;
the old text grounder does not. ERE and relationship validation are not implemented.
