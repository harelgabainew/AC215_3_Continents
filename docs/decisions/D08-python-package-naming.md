# D08 — Python package naming

| Field | Value |
|---|---|
| Decision ID | D08 |
| Date | 2026-10-04 |
| Status | Accepted by Harel on 2026-10-04 · **team confirmation pending** (participants per tracker: Harel, Pam, Martin). |
| Participants | Harel (decided); Pam and Martin to confirm |

**Question:** Keep legacy `ef_*` package names or rename? The flat `src/` placeholders also collided: four components each exposed a package literally named `src`.

**Selected option:**

Each Python component uses a `src/` layout with one named package:

| Component | Package path | Import |
|---|---|---|
| API | `services/api/src/antagonist_api/` | `from antagonist_api ...` |
| RAG API | `services/rag_api/` (flat, no `src/`; superseded `services/pipeline` on 2026-10-14) | `from services.rag_api.chroma_store import ...` |
| ML | `ml/src/antagonist_ml/` | `from antagonist_ml ...` |
| Contracts | `packages/contracts/src/antagonist_contracts/` | `from antagonist_contracts import ClaimSpec` |

No code may import `src`. If the starter's `ef_contracts` v0.1.0 is recovered, port its definitions into `antagonist_contracts` instead of adding a second package.

**Out of scope, still open:** the environment-variable prefix (`EF_*` starter names vs a new prefix). Pam decides it when wiring runtime configuration.

**Alternatives considered:** Keep legacy `ef_*`; leave modules flat under `src/`.

**Reason and evidence:** No starter code has been adopted, so there are no existing `ef_*` consumers to break; renaming now costs nothing. Flat `src/` packages would collide on install.

**Affected requirements/interfaces/tasks:** MS2-001, MS2-004; SRS §6.1 and Guide §8.5 still describe `ef_*` as the legacy starting point. Update them in the MS2-002 documentation review (SRS change procedure §11.2).

**Follow-up owner and review date:** Pam: package names in component `pyproject.toml` files when locks are generated (MS2-005).
