# Executable FRED claim templates

fred_popular_1000.jsonl contains 3,000 templates across the 1,000-series metadata
catalog: increased, decreased and unchanged for each ID. Dates come from the
catalog's first and last observation dates.

Grounding labels identify series, dates and operator. **No support/refute truth
labels or observed values are generated.** Run the claim through the analysis
API to fetch its two FRED values and calculate a verdict.

Regenerate from the root with:
`uv run --project services/api --locked python scripts/generate_examples.py`.

All examples use origin=synthetic_template and family_id=series_id. They are
not a held-out natural-language benchmark or a prepared training split.
