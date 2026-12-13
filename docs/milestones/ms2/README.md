# MS2 — implementation and evidence record

Coordinator: Harel. This index preserves the dated MS2 releases, experiments and
evidence. Their test counts, versions and then-open tasks describe those records,
not the current work queue. Use the [current architecture](../../architecture/current-technical-architecture.md)
and [setup guide](../../../README.md#setup-and-installation) for the implemented
system; the [November 4 MS3 draft](../ms3/PLAN_ms3_v2.md) describes proposed next work.

- [October 17 frontend release](frontend-integration-2026-10-17.md): canonical review workspace, cleanup, reliability checks and remaining backend gaps.
- [Grounding time context](grounding-time-context.md): relative dates, expanded wording, exact-period safeguards, model compatibility and real-data checks.
- [Training containers and clean-checkout validation](evidence/harel-2026-10-18/training-containers.md): locked model A CPU training, root/Makefile cleanup, binary attributes and isolated live acceptance; no production model replacement.
- [Early October 18 raw-text evaluation and joint review](completion-plan-2026-10-18.md#full-golden-raw-text-evaluation-october-18): the pre-compositional application decided one of 174 claims and abstained on 173. The separate 20-label joint review is not application accuracy.
- [Later October 18 compositional integration](../../../golden_dataset/integration-report-2026-10-18.md): 163/174 exact label matches through the integrated application, contract 0.8.0. The [October 20 command check](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/README.md#historical-command-check-october-20-2026) records 159/174 with four provider errors. These are separate dated runs, not interchangeable scores. [Evaluation explanation](../../research/evaluation-report.md).
- [Active reranking and classifier retirement](reranker-active.md): October 18 RAG release, its contract v0.7.0 transition and before/after validation; [D22](../../decisions/D22-active-reranking-and-model-retirement.md). Current contracts are documented in the [contract guide](../../architecture/contracts.md).
- [H1 model handoff](evidence/harel-2026-10-18/H1-model-handoff.md): versioned MiniLM download, checksums, restore instructions and local validation.
- [Martin's runtime handoff](evidence/martin-2026-10-18/README.md): recipient access/hash checks, startup and active reranking verified on his machine. Harel subsequently validated a clean worktree with an isolated fresh index and warmed model cache; cold-machine and remaining milestone acceptance are separate. Original JSON captures remain unchanged.
- [Historical shadow reranker integration](reranker-shadow.md): optional trained cross-encoder in RAG, unchanged analysis responses, CPU evaluation and live regression evidence. Automatic selection remains deferred; see [D21](../../decisions/D21-shadow-series-reranker.md).
- [Current technical architecture](../../architecture/current-technical-architecture.md): readable component, storage, model and deployment guide.
- [Whole pipeline logic and flow](../../architecture/claim-verification-flow.md): decision diagrams and a worked claim-to-verdict example.
- [Chunked retrieval integration](chunked-retrieval-integration.md): PR #3 resolution, index migration and validation.
- [October 16 integration summary](integration-update-2026-10-16.md): complete change summary, validation and fresh-checkout instructions.
- [1,000-series expansion](fred-1000-expansion.md): metadata catalog, examples and exact-ID execution.
- [Calculations and series selector](calculations-and-selector.md): active numerical policies and the retired upstream pilot.
- [Four-class verdict model](verdict-model.md): retired pilot, historical shadow inference and evaluation limits.
- [Recorded evidence](evidence/README.md): source-backed checks and synthetic evaluation reports.

Historical published deadline, checked October 4: **October 20, 2026, 10:00 PM ET**,
with the `milestone2` branch/full commit hash and team presentation. The older
plans and handoffs preserve the acceptance and submission questions open when
they were written. This index does not establish a submitted hash, final deck or
team sign-off; publishing development work to `main` alone does not establish them.
Current technical planning belongs in the linked MS3 draft.
