# Stronger structured grounding

> **Partly implemented; independent acceptance open** · Tracker: FUT-001 · Original MS2 candidate owner: Harel

The original direction was structured parsing and learned retrieval/reranking,
evaluated against the baseline before adoption (REQ-GRD-004).
[D22](../../decisions/D22-active-reranking-and-model-retirement.md) activated guarded
MiniLM candidate ordering in RAG. That model does not determine factual truth.

Jev 1.14.0 argument extraction and typed grounding are now promoted into production.
The [argument flow](../argument-verification-flow.md) preserves source spans/context,
per-claim eligibility and uncertainty before deterministic verification. The old
regex runtime parser is retired. Selected live checks and recorded regressions
are linked in the [integration evidence](../../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md).

Fresh independent semantic acceptance remains open. Harel and Martin share the
non-cloud work. Hosted Jev usage is not custom extractor training or evidence that
the project’s ERE training/cloud requirements have been fulfilled.
