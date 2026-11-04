# D10 — MS2 analysis pipeline order

**November 4 implementation note:** Jev now extracts source-linked statements and
asserted relationships before each statement’s retrieval and typed grounding.
The [current flow](../architecture/argument-verification-flow.md) uses Jev selections
and a reviewed compiler; the former production regex/composition parser is retired.
Indexed exact-ID/phrase supplementation remains in the retrieval adapter. The
original ordering decision and pending confirmations below retain their MS2 context.

| Field | Value |
|---|---|
| Decision ID | D10 |
| Date | 2026-10-04 |
| Status | Accepted by Harel on 2026-10-04 · **team confirmation pending**. |
| Participants | Harel (decided); Martin and Pam to confirm |

**Question:** Does grounding run before or after retrieval?

**Selected option:**

```text
User economic claim
        ↓
Raw claim embedding
        ↓
Chroma retrieval
        ↓
Top-K FRED series candidates (SeriesCandidate[])
        ↓
Claim Grounding Model
  - choose series
  - identify time range
  - identify operator
  - identify quantity if present
        ↓
Exact FRED observation lookup (requested from FRED at analysis time — D14)
        ↓
Deterministic verifier
        ↓
SUPPORTED / REFUTED / INSUFFICIENT_EVIDENCE (or reasoned abstention)
        ↓
Source + values + calculation (+ score, see note)
        ↓
Frontend
```

Retrieval runs **before** grounding: `ClaimGrounder.ground(text, candidates)` chooses among retrieved candidates, as in SRS §6.3.

**Note on "confidence":** a displayed score must be labeled as a ranking/model score. It is not a calibrated probability that the claim is true, unless calibration evidence exists (REQ-ML-009, FUT-007). For MS2, show the score type rather than a "confidence %".

**Alternatives considered:** Grounding first, then retrieval (from an earlier team brief).

**Reason and evidence:** Follows SRS §6.3 and Guide §4.2. It gives clean boundaries: Martin produces `SeriesCandidate[]` and exact observations; Harel's model consumes the candidates and produces `ClaimSpec`.

**Affected requirements/interfaces/tasks:** `antagonist_api.orchestration.analysis_pipeline`; MS2-013, MS2-018, MS2-020; SRS §6.3.

**Follow-up owner and review date:** API lead (D01) implements; Harel reviews at first integration (G3).
