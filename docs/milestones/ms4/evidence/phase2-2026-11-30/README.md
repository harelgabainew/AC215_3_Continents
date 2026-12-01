# Phase 2 implementation — November 30, 2026

**Implemented locally** on `feat/ms4-frontend-cleanup`, based on `bff5d4f`.
Harel approved the [revised standalone preview](../../previews/phase2-review-2026-11-30-v2/README.md)
and authorized Phase 2. The implementation is ready for his review at
**http://127.0.0.1:5175**. No commit, push, merge or cloud deployment was performed.
Phase 3 has not started.

## Implemented scope

- Claim evidence retains the full original argument, current subclaim cards and
  expanded relationship/ERE panel. **At a glance** summarizes the existing checks
  without inferring overall argument validity or causal support.
- Discussion retains its processing block and full original comment/thread cards.
  **Evidence coverage** counts extracted statements, not comments or supporting
  positions. A numeric result without source binding is not attributed evidence.
- Tags appear directly on each comment: position toward the main post, overlapping
  content types, inflammatory-language presence and uncertainty. Main-post forced
  self-support is omitted. Unknown/unavailable or low-probability fields are not
  presented as neutral/negative findings. The existing full classification disclosure
  remains available; there is no new overview route or aggregate filter section.
- **View evidence** now has an exact observation table, calculation, source details,
  interpretation, limitations and complete factual receipt. Existing dates, units,
  missing values, source links, revision metadata and ERE boundaries remain intact.
- **Original comment & details** groups source text, readable classification,
  independent factual checks, relationships, attribution/spans, warnings and the
  complete contribution record. An unresolved check opens its existing reason and
  execution record; inspecting it does not submit another analysis.
- A missing result is no longer universally labeled “No factual claim to check.”
  Pending, failed, clarification, skipped and completed nonfactual cases retain
  distinct wording. Classification is separate from the numerical outcome.
- Perspectives summaries, conclusions, role ordering and generation behavior are
  unchanged. Its evidence links share the improved factual inspector. Both Claim
  and Discussion retain their existing endpoints and contracts.

No backend/provider logic, agent prompts, ERE profile, reranker, dependencies,
Docker/Pulumi configuration or production data was changed. Application code imports
no experiment or golden-answer material. The two prior previews and original audit
observations remain preserved.

## Verification

| Check | Result | Evidence |
| --- | --- | --- |
| Pinned Node 22.23.3 full frontend gate | Contracts, format, lint, types, **148 unit/render tests** and production export passed | [Final build](frontend-build-final.log) |
| Windows desktop/mobile browser suite | **36 passed, 4 opt-in live tests skipped** | [Final log](browser-windows-final.log) |
| Pinned Playwright 1.64.1 Linux suite | **36 passed, 4 opt-in live tests skipped** | [Final log](browser-linux-final.log) |
| Browser → Nginx → FastAPI → ERE isolated checks | **9 passed**, controlled/recorded providers | [Integration log](integration.log) |
| Dependency audit | Passed policy; 5 moderate/low advisories, zero unexcepted high/critical | [Audit](npm-audit.log) |
| Recorded-result UI capture | 16 desktop/mobile screenshots; coverage, tags, exact evidence and unresolved-check inspection exercised | [Capture log](capture.log), [capture helper](capture-phase2.mjs) |
| Local runtime | Frontend page/health HTTP 200; all six application services healthy | [Health](local-health.json) |

New unit coverage checks mixed results, partial grounding, insufficient evidence
without a calculation, withheld source attribution, provider errors, zero statements,
pending/failed sources, explicit result-ID lookup, overlapping tags and field-specific
uncertainty. New browser tests exercise the approved page hierarchy, drawer contents,
keyboard closing/focus, original sources, tag placement, navigation and unchanged
Perspectives conclusions.

The initial browser suites each had only the two expected evidence-drawer screenshot
failures. Their logs remain preserved. Four reference images were reviewed and
updated: desktop/mobile × Windows/Linux `evidence-drawer.png`. The final suites
ran without snapshot updates. Input, claim-review, evidence-map and Perspectives
references did not change. A TypeScript inference issue in the tag helper was
corrected before the full build gates.

These checks validate frontend behavior, typed data handling and the isolated
production HTTP path. They are not fresh Jev/FRED/Vertex quality measurements.
The real provider smoke tests remained opt-in and skipped; the PCE and unemployment
screens below replay saved responses. No claim of new grounding accuracy or cloud
acceptance is made.

## Screenshots of the implemented app

| Screen | Desktop | Mobile |
| --- | --- | --- |
| Claim evidence / At a glance | [PNG](screenshots/claim-desktop.png) | [PNG](screenshots/claim-mobile.png) |
| Claim evidence drawer | [PNG](screenshots/claim-drawer-desktop.png) | [PNG](screenshots/claim-drawer-mobile.png) |
| Partial claim coverage | [PNG](screenshots/partial-desktop.png) | [PNG](screenshots/partial-mobile.png) |
| Partial claim's completed fact | [PNG](screenshots/partial-drawer-desktop.png) | [PNG](screenshots/partial-drawer-mobile.png) |
| Discussion evidence / tags | [PNG](screenshots/discussion-desktop.png) | [PNG](screenshots/discussion-mobile.png) |
| Original comment & details | [PNG](screenshots/comment-drawer-desktop.png) | [PNG](screenshots/comment-drawer-mobile.png) |
| Unresolved-check inspection | [PNG](screenshots/unresolved-check-desktop.png) | [PNG](screenshots/unresolved-check-mobile.png) |
| Unchanged Perspectives | [PNG](screenshots/perspectives-desktop.png) | [PNG](screenshots/perspectives-mobile.png) |

Capture sources are named in `capture-phase2.mjs`: the saved November 30 real PCE
response, recorded ARG-019, and the saved November 21 unemployment discussion.
Every API request in those capture contexts is intercepted. No illustrative tags
from the design-only preview are shipped as runtime output.

## Local handoff

The existing Compose web service was rebuilt with the full gate, then replaced
using the same Discussion/Vertex Compose files with `up -d --no-deps web`.
The API, worker, RAG, ERE and Chroma services were left running with their existing
data/configuration. The temporary integration project and browser-test containers
were removed after checks; application volumes were not removed.

Open **http://127.0.0.1:5175**, refresh if the old browser bundle is still open,
and use the normal Claim/Discussion input. Saved preview HTML remains separate
from the actual app. Interactive clarification, paste intake, agent improvements
and broader ERE/reranker fixes remain later-phase work.
