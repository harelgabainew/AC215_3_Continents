# Harel — workstream

**Current workstream · reconciled November 12, 2026.** See the [team allocation](README.md)
and [MS3 task board](../PROJECT_TRACKER.md#task-board).

Harel and Martin share argument extraction, verification integration, ERE research,
data/model/evaluation, contracts, explanation, frontend and application tests. Pam
owns cloud execution/deployment. Name a lead/reviewer per task and hand over locked
entrypoints, artifact contracts, validation and resource expectations.

Harel is the sole MS3 plan audit reviewer. His
[audit is Finished](../milestones/ms3/audit/audit-harel.md), and its original
observations and corrections remain the source for the requested
[November 4 draft](../milestones/ms3/PLAN_ms3_v2.md). No Martin/Pam audit or team
discussion is a prerequisite. Implementation reviews and engineering decision
gates remain separate; the completed plan audit does not establish team agreement.

Pam's [November 11 cloud record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
now supplies deployed services, Firebase sign-in/Hosting, a live factual API
result, correlated logs and a successful Vertex ERE bundle pipeline. Cloud MiniLM
is off. Shared follow-up remains independent semantic acceptance, broader ERE
profiles, held-out evaluation/uncertainty and generated explanation; cloud
training/operational gaps remain explicit in that record.

## November 6 ERE integration handoff

The monthly CPI-growth → unemployment-level pilot is connected to passed factual
gates and a separate statistical-context panel on contract 0.10.0. The
[implementation record](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
separates offline, browser and real-provider validation. Harel requested the
documentation update, [Martin's detailed review](../milestones/ms3/ERE_MARTIN_REVIEW.md)
and publication to main. This does not imply Martin's approval, cloud deployment
or completed MS3 forecasting. Broader profiles, held-out evaluation, calibrated
uncertainty and shared-host publication remain explicit follow-ups.

The following handoff is preserved as October 18 history. Its contract version and
then-next steps describe that release. Current interfaces and coverage are in the
[contract guide](../../packages/contracts/README.md) and
[verification flow](../architecture/claim-verification-flow.md).

## October 18 model handoff

Removed the logistic selector and verdict tree; integrated MiniLM into active
RAG ordering with an explicit dollar-basis guard and contract v0.7.0 provenance.
The deterministic grounder/verifier remain. Export lives in
`ml/src/antagonist_ml/training/export_reranker.py`; runtime and policy live in
`services/rag_api/reranker.py` and `ranking_policy.py`. No production code imports
experiments. Source-separated tests and limits are in the
[release report](../milestones/ms2/reranker-active.md).

Next: independent human-reviewed retrieval/grounding evaluation, broader safe
wording coverage and Martin/Pam review. Ordering is active; automatic semantic
series selection is not. Unreviewed synonyms formerly handled by the selector
may now abstain. B/C/D remain experimental, and publication does not imply
milestone acceptance.
