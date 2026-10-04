# packages/contracts/examples

> **Milestone 2 · DRAFT pending MS2-004 review (Harel + Martin)**

Synthetic example payloads for contract tests and UI development. **None of this is real data.**

- Every response uses `execution_mode: "fixture"`, provider `Synthetic fixture`, and the fictional series `SYNTH_ACTIVITY`. Following SRS §7.4, real-looking series IDs (e.g. `UNRATE`) are never paired with invented values.
- The values (May 100, June 110, July missing) come from the SRS's own illustration.
- Fields marked "Proposed" in `apps/web/src/types/analysis.ts` (`selected_series`, `grounding`, `source_url`, the readiness and error bodies) are draft additions to the SRS object list.

| File | Scenario |
|---|---|
| `analysis_response.supported.json` | In-scope claim; complete observations; predicate holds → `SUPPORTED` |
| `analysis_response.refuted.json` | Same evidence; opposite predicate → `REFUTED` |
| `analysis_response.insufficient.json` | In-scope claim; a required observation is missing → `INSUFFICIENT_EVIDENCE` (`MISSING_OBSERVATIONS`) |
| `analysis_response.out_of_scope.json` | Causal claim → `out_of_scope`, verdict `null` (`CAUSAL_METHOD_REQUIRED`), HTTP 200 |
| `error.422.json` | Invalid request body |
| `error.503.json` | System not ready for real analysis |

The frontend uses these only when `VITE_ENABLE_FIXTURES=true`, which shows an unmissable FIXTURE banner. Its tests also check that every calculation cites only observations present in the same response (REQ-VER-002).
