# Current UI decisions

**November 4 update:** the Single claim mode now accepts one person's argument
with multiple subclaims. The forum remains separate. Parent text, individual
results/evidence and relationship factual gates are implemented; ERE is not.
The [current argument flow](../architecture/argument-verification-flow.md) defines the implemented runtime and evidence boundaries.


The accepted frontend baseline is recorded in [D20](../decisions/D20-canonical-frontend.md)
and the dated October 17 release. The table describes current implemented behavior;
the November 4 documentation review does not establish a new browser test run.
Current work allocation is in the [team map](../team/README.md).

| Topic | Implemented behavior |
|---|---|
| Canonical app | `apps/web`; React/TypeScript with Vinext/Vite static export, served by unprivileged Nginx |
| Styling | Existing Tailwind/global styles, locally pinned licensed fonts, Base UI primitives and Lucide icons; approved unused layout/template styles removed |
| Workspace | Input → Claims & evidence → Perspectives, with claim review and evidence-map tabs |
| Live input | Single claim accepts one person’s argument and calls Jev through the backend; a local example fills the input. The backend searchable examples picker is not connected. |
| Review controls | Parent argument editing/recheck and inclusion, original input, independently selected subclaims, evidence map and evidence sheet |
| Interpretation and calculation | Render authoritative API fields and evidence IDs; no browser recalculation of live truth |
| Verdicts | Supported, Refuted, Insufficient evidence and eligibility-specific notices; ambiguous input shows Needs clarification. Opinion and Context-dependent remain demo-only classifications. |
| Perspectives | Live included evidence and navigation work; generated opposing cases and synthesis show unavailable states until backend support exists |
| Discussion and screenshot | Explicit demos retain fixture analysis, scripted cases, image preview and manual transcription; no live extraction or automated OCR |
| Errors | HTTP/network/validation failures stay distinct from verdicts; no automatic demo fallback. Readiness/analysis browser deadlines are 180/330 seconds with separate cancellation; the API bounds analysis at 310 seconds. |
| Recovery and persistence | Render boundary offers reload; workspace state is in memory and reload clears it |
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
still requires applicable inference/ERE evidence and faithful generated explanation.
Debate agents remain optional; OCR is outside the proposed minimum.
