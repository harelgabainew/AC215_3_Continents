# D15: First executable UNRATE slice

Date: 2026-10-15. Scope authorized by Harel in the implementation request.
Martin and Pam's review of this implementation is still pending.

Implement one series end to end before adding more query types or time series.
The selected series is FRED UNRATE: national unemployment, Percent, Monthly,
Seasonally Adjusted. Compare two explicit monthly points with higher, lower or
unchanged. No annual aggregation, quantity claims, relative dates, subgroup
inference, causality or historical-vintage reconstruction.

For this bounded slice, Harel takes the rule grounder, deterministic verifier
and integration work contemplated by D01's fallback. This records the requested
work; it does not claim a new team-wide ownership agreement.

The grounder is explicitly a rule baseline. Retrieval chooses candidates from
Martin's pinned embedding index; similarity cannot produce a verdict. The
verifier checks semantics and provenance, then compares exact decimal values.

D14's metadata-only storage is implemented. Observations come from the official
FRED API at request time. Contract v0.2.0 adds realtime dates, acquisition time,
and catalog/verifier versions. Legacy synthetic examples retain nullable
snapshot fields; live results set those to null.

Docker provides one ingestion job and three runtime services. ML inference is a
library in the analysis API; offline training is deferred. External failures
produce 503, while unsupported claims or missing observations abstain.

Evidence and reproducible commands:
[UNRATE first slice](../milestones/ms2/unrate-first-slice.md).
