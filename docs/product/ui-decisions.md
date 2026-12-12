# Current UI decisions

**December 12 Perspectives order (Martin):** for case-coverage reports, Martin
chose a top-to-bottom flow (target under debate, supporting and opposing cases,
then the arbiter's ruling) over the arbiter-first order. Harel's MS4 audit
recommended carrying arbiter-first forward
([audit](../milestones/ms4/audit/audit-harel.md)); this records Martin's decision
for this view, not team agreement. The ruling's Established / Still open /
Rejected columns come from the coverage record and checks. Frontend only; local,
not deployed. See `apps/web/features/discussion/CaseFlow.tsx`.

**November 30 local implementation:** Harel approved the revised MS4 Phase 2 HTML
and authorized implementation. Claim evidence retains the original argument,
subclaim cards and relationship panel, with At a glance and organized evidence
inspection. Discussion evidence adds coverage and per-comment classification tags
to the existing source cards. There is no new overview page. Perspectives report
presentation remains unchanged and will be revisited with the agents in Phase 5.
See [the implementation/checks](../milestones/ms4/evidence/phase2-2026-11-30/README.md).
This is local work, not a cloud release.

**November 12 deployment reconciliation:** Firebase Google sign-in, account
controls, runtime API/auth configuration and Firebase Hosting are implemented.
The [November 11 screenshot/checks](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
show hosted sign-in/readiness and a separate API verdict, not a browser result
screenshot or complete cloud ERE flow. Local Compose still uses Nginx.

**November 6 update:** the Single claim mode now accepts one person's argument
with multiple subclaims. The forum remains separate. Parent text, individual
results/evidence and relationship factual gates are implemented, with separate
optional ERE statistical context for compatible passed gates.
The [current argument flow](../architecture/argument-verification-flow.md) defines the implemented runtime and evidence boundaries.


The accepted frontend baseline is recorded in [D20](../decisions/D20-canonical-frontend.md)
and the dated October 17 release. The table describes current implemented behavior;
the November 4 documentation review does not establish a new browser test run.
Current work allocation is in the [team map](../team/README.md).

| Topic | Implemented behavior |
|---|---|
| Canonical app | `apps/web`; React/TypeScript static export, served by local unprivileged Nginx or Firebase Hosting with runtime API configuration |
| Hosted access | Firebase Google sign-in/account control, ID tokens and API email allowlist; not saved analyses, persistent profiles or discussion history |
| Styling | Existing Tailwind/global styles, locally pinned licensed fonts, Base UI primitives and Lucide icons; approved unused layout/template styles removed |
| Workspace | Input → Claims & evidence → Perspectives. Current arguments have one Claim review view; legacy compatibility/demo views retain their evidence maps. |
| Live input | Single claim accepts one person’s argument and calls Jev through the backend; a local example fills the input. The backend searchable examples picker is not connected. |
| Review controls | Parent argument editing/recheck, full original input, independently selected subclaims, At a glance/Evidence coverage summaries and organized evidence/source sheets. No browser-derived verdict. |
| Interpretation and calculation | Render authoritative API fields and evidence IDs; no browser recalculation of live truth |
| Verdicts and classification | Supported, Refuted, Insufficient evidence and eligibility-specific notices. Discussion tags separately describe stance, overlapping content types and inflammatory language; uncertain/unavailable fields remain explicit. These tags are not factual verdicts. |
| Statistical context | Neutral ERE panel after exact metric/gate checks; expandable fitted/claim windows, controls, lags, BIC history, limitations and artifact provenance; errors preserve factual results |
| Perspectives | Discussion supports optional arbiter/supporting/opposing reports with evidence citations and explicit unavailable states. Case-coverage reports read top to bottom: target, both cases, then the arbiter's ruling with outcome columns computed from the checks (December 12, Martin's decision; earlier phases placed the arbiter first). Single claim still shows the Discussion-only notice. |
| Discussion and screenshot | Local November 30 increment: paste the post/comments together, review authors/boundaries/main post and select within existing limits, then submit one attributed batch. Structured entry remains available. Jev classification and per-source verification are unchanged. Clarification, independent comparison focus and no-target mode remain planned; screenshot/demo code is separate and no automated OCR is implemented. |
| Errors | HTTP/network/validation failures stay distinct from verdicts; no automatic demo fallback. Readiness/analysis browser deadlines are 180/330 seconds with separate cancellation; the API bounds analysis at 310 seconds. |
| Recovery and persistence | Claim state is held in memory. Discussion retains an opaque job ID in session storage and can resume its authorized job. There is no account analysis history. |
| Provenance | Source links, observations, calculation, definitions and separate candidate-reranking provenance remain inspectable; scores are not truth probabilities |
| Export | JSON export and its unused code were removed at the user's request |
| Retained optional code | `navigation-menu.tsx` reserved for future use; feature-detected demo WebMCP tools remain |
| Browser checks | Targeted desktop/mobile Chromium workflows and visual references; no additional browser engines or accessibility framework |

Live evidence never passes through scripted demo calculations or synthesis.
Keyboard/focus and reduced-motion behavior remain part of the existing interface.
See the [frontend guide](../../apps/web/README.md) for the full capability/gap table,
source organization and test commands.

## Implemented argument integration and remaining MS3 work

The Single claim workspace now renders the parent argument, zero-to-six statement
executions, independent factual results, and separately unassessed relationships.
A failed required fact blocks the relevant positive all-of argument without
overwriting another subclaim’s verdict. Supported facts do not prove causation.
Conditional, alternative and ambiguous structures remain explicit unsupported or
unresolved cases. Editing the parent reruns the entire argument and hides stale
results. Discussion remains a separate demo.

The [MS3 plan](../milestones/ms3/PLAN_ms3_v2.md#10-explanation-and-the-live-frontend)
still requires broader validated ERE coverage, evaluated forecasting/uncertainty
and faithful generated explanation. The current frozen report is in-sample
predictor-selection context, not a causal assessment or a factual verdict.

The current heading **Relationship: Not assessed** describes the unestablished
inference; it can coexist with a completed ERE report. **Predictor not retained**
means the predictor was removed by model selection over the report's full fitted
sample, not that either historical claim is false. See [stage 3 evidence](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md).
Debate agents remain optional; OCR is outside the proposed minimum.
