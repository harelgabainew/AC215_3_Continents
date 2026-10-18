# MS2 — FRED-first reproducible vertical slice

Coordinator: Harel. The bounded live FRED path, calculations and model baselines
are implemented. Broader milestone acceptance, team review and submission are
still separate tasks.

- [October 17 frontend release](frontend-integration-2026-10-17.md): canonical review workspace, cleanup, reliability checks and remaining backend gaps.
- [Grounding time context](grounding-time-context.md): relative dates, expanded wording, exact-period safeguards, model compatibility and real-data checks.
- [Training containers and clean-checkout validation](evidence/harel-2026-10-18/training-containers.md): locked model A CPU training, root/Makefile cleanup, binary attributes and isolated live acceptance; no production model replacement.
- [Golden raw-text evaluation and joint review](completion-plan-2026-10-18.md#full-golden-raw-text-evaluation-october-18): all 174 saved responses and 20 confirmed labels; the application decided one claim and abstained on 173. [Evaluation explanation](../../research/evaluation-report.md).
- [Active reranking and classifier retirement](reranker-active.md): current RAG ordering, contract v0.7.0 and before/after validation; [D22](../../decisions/D22-active-reranking-and-model-retirement.md).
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

Due (published, checked 2026-10-04): **October 20, 2026, 10:00 PM ET**. Submit the `milestone2` branch and its full commit hash on Canvas, plus a 15-minute team presentation. Re-check Canvas/Ed.

Remaining submission work: fill in the milestone record (Tracker §10), finalize
slides and scope disclosures, and record the submitted hash outside the frozen
tree (Guide §12.4). Publishing development work to `main` is not the milestone
submission or team acceptance.
