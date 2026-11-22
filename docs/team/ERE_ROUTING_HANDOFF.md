# ERE routing handoff

**Current behavior.** Jev and its factual gate are unchanged. With on-demand
ERE enabled, a passed gate for one historical premise and one historical
conclusion can trigger a fit for their two grounded FRED series. This includes
an asserted "therefore" link with unspecified inference kind; predictive links
do not trigger a historical fit. Without the opt-in, only the frozen pilot can
attach ERE context. Neither a passed gate nor predictor retention is a causal test.

**Dates.** "Inflation increased in June, therefore unemployment increased" uses
June for the factual checks where applicable, not as the fitting window. The
default ERE window starts in January 2000 and ends at the latest complete period,
subject to common coverage. "After COVID, increased inflation led to higher
unemployment" may instead qualify the *relationship itself* (for example, March
2020 onward). Extracting and applying such relationship-specific bounds is
deferred. The web app does not parse or apply them today.

**Proposed team follow-up.** Route asserted historical causal claims and
asserted historical lead–lag relationships (for example, "higher inflation is
followed by higher unemployment") to on-demand ERE v2. Do not route simple
co-movement ("inflation and unemployment both rose in June") or mere
chronological narration. Verify concrete historical claims separately. For a
general historical relationship with no point-in-time claims, do not require
invented factual prerequisites. Pass the outcome and explanatory FRED IDs
and any explicit relationship window once that is supported. Report predictor retention as in-sample
statistical context, not proof of causation.

See the [standalone v2 API](../../services/ere/README.md#on-demand-v2).
