# Phase 3 local evidence

Start with the [implementation and validation report](../../documents/PHASE3_IMPLEMENTATION_REPORT.md).
This directory does not establish acceptance or publication.

| Artifact | Meaning |
|---|---|
| `final-summary.json` | Current implementation hashes and controlled test counts |
| `api-tests-final.log` | Locked API suite: 5,388 passed |
| `web-build-final.log` | Frontend gate: 167 tests, schemas/format/lint/types and build |
| `browser-tests-final.log` | Linux browser suite: 46 passed, four live cases skipped |
| `rag-tests-final.log` | Network-isolated RAG suite: 113 passed, two checkpoint cases skipped |
| `preparation-desktop.png`, `preparation-mobile.png` | Controlled browser fixtures |
| `live-compound-*.png` | Actual saved real-provider results displayed in local browser |
| `live-headline-blocked.png` | Actual saved headline after clarification, still blocked |
| `local-browser-review.json` | Saved-result navigation; no new provider calls, no page errors |
| `integrated-live/` | Approved batch B: 11 sessions, raw provider and HTTP/worker evidence |
| `integrated-live/legacy-baselines/` | Two additional approved original-image comparisons |
| `live/` | Preserved earlier partial milestone-A batch; window expired |

The latest admission snapshot, including the two legacy baselines, is
`integrated-live/legacy-baselines/admission-after.json`. Earlier admission snapshots
remain unchanged. The cost ledger JSON in `integrated-live/vertex-budget.json`
includes $1.407825 cumulative accounted Vertex usage; the legacy baselines did
not call Vertex. See the report for scope, denominators and unresolved failures.

The browser preview on port 5177 displays saved sessions from the API on 8004.
It has no new analysis worker/provider credentials. The existing application on
5175 remains unchanged. Saved sessions expire after 24 hours; these artifacts
remain as dated evidence.
