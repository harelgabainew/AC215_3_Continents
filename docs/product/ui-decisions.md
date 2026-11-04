# Current UI decisions

The accepted frontend baseline is recorded in [D20](../decisions/D20-canonical-frontend.md)
and the dated October 17 release. The table describes current implemented behavior;
the November 4 documentation review does not establish a new browser test run.
Current work allocation is in the [team map](../team/README.md).

| Topic | Implemented behavior |
|---|---|
| Canonical app | `apps/web`; React/TypeScript with Vinext/Vite static export, served by unprivileged Nginx |
| Styling | Existing Tailwind/global styles, locally pinned licensed fonts, Base UI primitives and Lucide icons; approved unused layout/template styles removed |
| Workspace | Input → Claims & evidence → Perspectives, with claim review and evidence-map tabs |
| Live input | Single claim calls the existing backend; a local example fills the input. The backend searchable examples picker is not connected. |
| Review controls | Filters, inline edits/rechecks, inclusion, original input, evidence map and detailed evidence sheet are retained |
| Interpretation and calculation | Render authoritative API fields and evidence IDs; no browser recalculation of live truth |
| Verdicts | Supported, Refuted, Insufficient evidence and eligibility-specific notices; ambiguous input shows Needs clarification. Opinion and Context-dependent remain demo-only classifications. |
| Perspectives | Live included evidence and navigation work; generated opposing cases and synthesis show unavailable states until backend support exists |
| Discussion and screenshot | Explicit demos retain fixture analysis, scripted cases, image preview and manual transcription; no live extraction or automated OCR |
| Errors | HTTP/network/validation failures stay distinct from verdicts; no automatic demo fallback. Readiness/analysis deadlines are 30/90 seconds with separate cancellation. |
| Recovery and persistence | Render boundary offers reload; workspace state is in memory and reload clears it |
| Provenance | Source links, observations, calculation, definitions and separate candidate-reranking provenance remain inspectable; scores are not truth probabilities |
| Export | JSON export and its unused code were removed at the user's request |
| Retained optional code | `navigation-menu.tsx` reserved for future use; feature-detected demo WebMCP tools remain |
| Browser checks | Targeted desktop/mobile Chromium workflows and visual references; no additional browser engines or accessibility framework |

Live evidence never passes through scripted demo calculations or synthesis.
Keyboard/focus and reduced-motion behavior remain part of the existing interface.
See the [frontend guide](../../apps/web/README.md) for the full capability/gap table,
source organization and test commands.

## Planned MS3 change

The [MS3 plan](../milestones/ms3/PLAN_ms3_v2.md#10-explanation-and-the-live-frontend)
requires live argument extraction, independent subclaim results, inference/ERE
evidence and a faithful generated explanation. Current discussion demo dispatch,
single-claim response guards and state must be deliberately extended. Those planned
screens and contracts are not available yet. Debate agents remain optional, and
OCR remains outside the proposed minimum. Update this capability table with code
and validation when each change actually lands.
