# Phase 4 publication and local handoff

Subsequent local correction: Harel requested removal of daily submission limits for his development identity. See [diagnosis and correction](PHASE4_CAPACITY_DIAGNOSIS.md); the exhausted-allowance paragraph below describes the publication checkpoint.

November 30, 2026. Implementation commit **210ff446ec274d3142bda2fd13f7b3b4660b8c6f**
is published to `feat/ms4-frontend-cleanup` in `harelgabainew/AC215_3_Continents`.

- [Tests run 46517016760](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46517016760)
  completed successfully, including offline backend/contract checks, browser and
  Nginx/API integration, frontend quality/security/coverage, infrastructure and the
  final backend coverage gate.
- [Reranker environment run 46517016772](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46517016772)
  completed successfully. These are offline environment checks, not live training.
- Fixed the earlier branch's data-integrity failure by registering new versioned
  evidence artifacts in `data/manifest.json`. Existing entries were preserved;
  untracked local experiments and historical audit browser captures were excluded.
- Rebuilt local API, web and RAG images and restarted the local API/web/RAG and
  separate Claim/Discussion workers. The existing Chroma/ERE services were retained.
  API/worker configuration fingerprints matched for each workflow.
- Verified HTTP 200 from the actual frontend health route, proxied API health,
  Claim preparation capabilities and Discussion capabilities. Local preparation,
  Discussion and synthesis are enabled. No paid readiness/analysis call was made.

Review UI: **http://127.0.0.1:5175**. API: **http://127.0.0.1:8002**.
The normal shared daily allowance is exhausted, so new analyses can be blocked.
Harel requested preparation of a [bounded manual-review allowance](PHASE4_MANUAL_REVIEW_ALLOWANCE.md);
it is not activated. Usage and uncertain cost reservations remain intact.

The [Phase 4 implementation report](PHASE4_IMPLEMENTATION_REPORT.md) and its
offline evidence remain the technical handoff. Their earlier local/unpublished
status describes the checkpoint before this publication. Branch CI is not proof
of live-provider quality, semantic acceptance or cloud execution. The Phase 4
six-session live batch remains deferred; nothing was deployed to the cloud.

The next proposed work is [Phase 5: agent inspection and concise explanations](PHASE5_IMPLEMENTATION_PLAN.md).
Start with offline traces, then an HTML review, before changing report contracts,
agents and UI. Claim gets its own assessment after the shared explanation boundary
is validated. Harel has requested planning, not Phase 5 implementation yet.
