# D22: active candidate reranking and classifier retirement

**November 12 current-use note:** this decision records the October 18 local
model-role change, not the current complete request path. The
[current flow](../architecture/argument-verification-flow.md) now uses Jev and
typed compilation under contract 0.10.0. Local active reranking remains supported;
the [November 11 cloud deployment](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
has `RERANKER_MODE=off` and no trained MiniLM weights in its RAG image. Original
authorization, contract version, results and review limits below remain history.

Date: October 18, 2026. Authorized by Harel. Supersedes D21's shadow-only
deployment restriction and the active classifier roles in D17/D18. Broader team
review and milestone acceptance remain separate.

Use the evaluated MiniLM cross-encoder to reorder RAG candidates. Remove the
logistic-regression series selector and decision-tree verdict classifier from the
application, including their training jobs, dependency extras, model-only data,
tests, settings, selector `/embed` route and shadow-verdict contract/UI consumers.
Preserve their complete baseline at `60acff1` and their dated research reports.

Grounding still requires a supported sentence, exact ID or reviewed alias, and
validated metadata. The deterministic verifier remains authoritative. No new
automatic series selection, broader parser, model retraining or LLM is introduced.

Default `active` mode loads local MiniLM weights and reranks at most five original
documents. `preserve-rules-dollar-basis-v2` preserves exact-ID/reviewed-alias
priority, stable ties and the remaining tail. Explicit real/nominal dollar wording
demotes opposing dollar units when both bases are present. This narrow policy
addresses three observed regressions; it is not a general units interpreter.
Weights and their immutable v1 manifest are unchanged; the runtime policy version
is separately reported.

Missing/incompatible weights, inference failure or a lock wait exceeding two
seconds preserve original candidates and disclose fallback status. This keeps
retrieval available without pretending neural ranking occurred. `shadow` and
`off` provide comparison and rollback. RAG readiness and checkpoint availability
are separate signals; no weights are automatically downloaded.

Contract v0.7.0 removes `verdict_model` and adds optional per-candidate reranking
provenance. Cosine distance retains its meaning. Envelope `model_version` denotes
a reranker actually applied to that request's candidates, or null; the grounder
has its own version. API/frontend must be deployed together.

The recheck improves the reused challenge/golden and new diagnostic sets but
slightly worsens the small official-release sets. It cannot recover absent
candidates. Removing the old selector also deliberately reduces unreviewed
wording coverage. See [results and limits](../milestones/ms2/reranker-active.md)
and [retired model recovery](../research/retired-models.md).
