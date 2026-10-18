# Architecture guides

Start with these two guides, updated through reference-time grounding `ca25e86`
and active reranking/classifier retirement on October 18, 2026. Earlier frontend
validation is recorded in the release report linked below.

| Guide | What it explains |
|---|---|
| [Current technical architecture](current-technical-architecture.md) | Components, storage, models, containers, interfaces, compatibility and implemented limits |
| [Whole pipeline logic and flow](claim-verification-flow.md) | Preparation, each request's decisions, a worked numerical example, outcome labels and model training |

The short [runtime](ms2-runtime.md), [contracts](contracts.md) and
[compatibility](compatibility-envelope.md) pages point to the relevant sections.
The [integration summary](../milestones/ms2/integration-update-2026-10-16.md)
records backend integration; the [October 17 frontend release](../milestones/ms2/frontend-integration-2026-10-17.md)
records the canonical interface and validation; the [root README](../../README.md)
contains setup commands.

The [active reranker report](../milestones/ms2/reranker-active.md) records the
latest model handoff: RAG reorders candidates while preserving their contents.
Rule grounding and deterministic verification remain authoritative. Experimental B/C/D models
are not installed in the application.

## Future architecture

The broader planned architecture remains in Guide §4.1 and `future/` (FUT-001–FUT-008).
It is separate from the implemented request path above. Comment-only placeholder
source files also exist for future components, each labeled `TODO — Future milestone`:

- `services/agents/`
- `services/api/src/antagonist_api/discussion/`
- `services/api/src/antagonist_api/multimodal/`

The frontend now implements the review workspace, evidence map and Perspectives
navigation in `apps/web/features/`. Discussion and screenshots retain explicit
demos; live extraction, generated arguments and synthesis still need backend work.

Guide §8.1 cautions against empty services for future ideas, so these must stay inert until promoted (Tracker §10).
