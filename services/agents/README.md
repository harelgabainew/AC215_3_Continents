# services/agents — Support / Refute / Arbiter

**November 21 clarification:** This directory remains retired MS3 scaffolding.
The actual MS4 support/oppose/arbiter implementation is in
`services/api/src/antagonist_api/discussion/` and the durable worker, using Vertex
Gemini 3.8 Flash. See [implemented flow](../../docs/architecture/discussion-verification-flow.md).
The unimplemented designation below applies to these old placeholders only.

> **Unimplemented; optional MS3 stretch work.**

These placeholders preserve the longer-term Support/Refute/Arbiter design. The
[MS3 plan](../../docs/milestones/ms3/PLAN_ms3_v2.md) prioritizes required argument
extraction, subclaim/inference evidence and a faithful generated explanation
before these agents. The required explanation is planned in the API discussion
component; it does not depend on implementing debate agents.

The eventual handoff should reuse authoritative claim results within a typed,
versioned argument evidence package. Its final agent contract remains deferred;
the current one-person argument `AnalysisResponse` 0.10.0 and optional frozen
ERE context are not an implemented debate-agent contract.

```text
verified shared evidence pool (immutable, versioned)
              |
       +------+------+
       v             v
  Support agent  Refute agent
       +------+------+
              v
           Arbiter
```

**Planned work:**
- Both agents receive the **same** immutable evidence package; no side-private evidence.
- Every factual assertion cites valid claim/evidence/calculation IDs; `evidence_guard.py` enforces this.
- Either agent may report that no valid case exists; equal-length cases are not required.
- The Arbiter preserves verified arithmetic and never declares a rhetorical winner.
- Evidence expansion goes back through the shared retrieval layer, creates a new package version visible to both sides, and runs with bounded rounds.
- Agent failure degrades to the claim/evidence results.

`evidence_guard.py` is comment-only scaffolding, not an enforcing runtime guard.
The production argument pipeline and browser's live Perspectives-unavailable
state do not invoke these agents. Scripted demo cases/synthesis are separate.
