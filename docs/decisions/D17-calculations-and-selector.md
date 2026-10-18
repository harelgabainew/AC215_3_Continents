# D17 — Expanded calculations and the first trained selector

**Superseded in part, October 18:** [D22](D22-active-reranking-and-model-retirement.md) removes both older classifiers and enables guarded candidate reranking. This dated decision remains history; deterministic calculations remain active.

Date: 2026-10-15. Harel authorized implementation of expanded deterministic
calculations followed by a small labeled dataset and trained series selector.
Implementation is complete locally; Martin/Pam review remains pending.

- Relative change is `(b-a)/a*100`, with strictly positive baseline. Zero and
  negative baselines abstain. Percent is distinct from percentage points.
- Percent amount claims round half up to the stated decimal places, maximum six.
  Absolute amount claims retain exact equality. Display rounding never determines
  the sign of a change.
- Year-over-year means the same calendar month exactly one year earlier. Only
  monthly series support this shorthand; explicit dated comparisons remain wider.
- Annual means require exactly 12 monthly values per calendar year. Enabled for
  UNRATE, PAYEMS and CPIAUCSL only. Fetch two bounded windows, no server-side FRED
  aggregation, imputation, partial-year average or downloaded full history.
- Arithmetic uses rational values constructed from decimal source strings;
  provenance/units/population validation precedes every calculation.
- The small selector uses frozen pinned query embeddings and trained logistic
  regression for three series plus reject. Explicit IDs still bypass the model.
  Dates, operators and scope guards remain rules. A model-selected series absent
  from semantic Top-5 is looked up by exact ID through Martin's validated index.
- Training is an explicit job. A plain JSON artifact is validated against catalog,
  feature/embedding revisions, coefficient shape and checksum. Missing configured
  artifacts fail readiness, rather than silently replacing model inference.
- Store only selected source observations inside the synthetic evaluation/training
  examples. This is an explicit dataset evidence exception to live non-persistence;
  it is not a full time-series store or historical vintage service.

FRED request semantics: [official observation API](https://fred.stlouisfed.org/docs/api/fred/series_observations.html).
The rounding and completeness rules above are this project's explicit policy.
