# services/agents — Support / Refute / Arbiter

> **TODO — Future milestone** · Tracker: FUT-003 (DEFERRED) · SRS: REQ-AGT-001–006 · Guide §7

Not part of MS2. These placeholders keep the long-term architecture visible. The MS2 `AnalysisResponse` is the handoff object these components will consume.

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
