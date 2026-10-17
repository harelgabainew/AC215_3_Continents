# Stronger structured grounding

> **TODO — Future milestone** · Tracker: FUT-001 (DEFERRED) · Candidate owner: Harel

**Eventual role:** Fine-tuned structured parser and learned retriever/reranker, compared against the MS2 baseline before adoption (REQ-GRD-004).

Not part of MS2. Promote only with an owner, scope, data, tests, and the current milestone rubric (Tracker §10).

Current partial implementation: the cross-encoder now has an optional
[RAG shadow integration](../../milestones/ms2/reranker-shadow.md) for measurement.
It does not authorize a series or change a verdict. Active grounding adoption and
the stronger structured parser remain deferred; this does not complete FUT-001.
