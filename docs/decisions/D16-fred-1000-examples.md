# D16: Executable examples for 1,000 popular FRED series

Date: 2026-10-15. Authorized by Harel, including explicit confirmation that all
1,000 series-ID examples should execute with live FRED lookups.

Extend D15 to UNRATE, PAYEMS and CPIAUCSL natural-language aliases and magnitude
claims. Add exact-ID, exact-observation-date directional comparisons for the
1,000-series metadata catalog. Do not infer missing geography, substitute dates,
compute unspecified aggregations or treat CPI levels as inflation rates.

The new reproducible metadata export is stored in configs/fred_catalog.json.
This expands D14's earlier Chroma-only metadata storage arrangement; it does not
introduce a numerical observation store. Generated examples contain grounding
labels, not support/refute labels. Numerical values are requested only on demand.

Keep the existing Docker volume and create a collection named by the metadata
hash. This preserves the old index and prevents mixed metadata revisions.
Readiness requires every catalog ID.

Reviewed aliases get explicit priority over semantic neighbors, following the
retrieval failure observed in the larger index. Match methods are disclosed.
A custom trained model and held-out evaluation remain future work.

[Implementation and evidence](../milestones/ms2/fred-1000-expansion.md).
Team review by Martin and Pam remains pending.
