# Stronger structured grounding

> **Unimplemented structured parsing; MS3 proposal** · Tracker: FUT-001 · Original MS2 candidate owner: Harel

**Original role:** Fine-tuned structured parsing and learned retrieval/reranking,
evaluated against the baseline before adoption (REQ-GRD-004).

**Implemented portion:** [D22](../../decisions/D22-active-reranking-and-model-retirement.md)
activates guarded MiniLM candidate ordering inside RAG. It does not authorize a
series interpretation or change the deterministic verdict. The former
[shadow integration](../../milestones/ms2/reranker-shadow.md) is historical.

**Proposed MS3 work:** [Argument extraction and safe grounding](../../milestones/ms3/PLAN_ms3_v2.md#5-argument-extraction-and-bounded-reasoning)
is required in Harel's requested draft, shared by Harel and Martin. Jev or another
provider must demonstrate semantic fidelity; custom extractor training is not
assumed. A validated structured-grounding adapter is separate from the current
rule parser. This plan does not complete FUT-001 or establish teammate agreement.
