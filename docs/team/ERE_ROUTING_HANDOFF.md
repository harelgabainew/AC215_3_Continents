# ERE routing handoff

**Current behavior.** Jev extracts directed links and already distinguishes
causal, predictive and unspecified inference. The factual gate checks the
referenced statements, and the adapter calls frozen ERE v1 only when the gate
passes and the pilot mapping matches. A gate pass is not a causal test, and
the adapter does not use the link kind to decide whether to fit a model.
Jev, the gate and the adapter were not changed.

**Proposed team follow-up.** Route asserted historical causal claims and
asserted historical lead–lag relationships (for example, "higher inflation is
followed by higher unemployment") to on-demand ERE v2. Do not route simple
co-movement ("inflation and unemployment both rose in June") or mere
chronological narration. Verify concrete historical claims separately. For a
general historical relationship with no point-in-time claims, do not require
invented factual prerequisites. Pass the outcome and explanatory FRED IDs
and the requested historical window. Report predictor retention as in-sample
statistical context, not proof of causation.

See the [standalone v2 API](../../services/ere/README.md#on-demand-v2).
