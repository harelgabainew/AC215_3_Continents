# packages/contracts/examples

> Legacy synthetic contract fixtures, retained for compatibility tests.

Synthetic example payloads for contract tests and UI development. **None of this is real data.**

- Every `analysis_response.*.json` fixture uses `execution_mode: "fixture"`, provider `Synthetic fixture`, and the fictional series `SYNTH_ACTIVITY`. Following SRS §7.4, real-looking series IDs (e.g. `UNRATE`) are never paired with invented values.
- The values (May 100, June 110, July missing) come from the SRS's own illustration.
- Current v0.9.0 live definitions and generated frontend types are documented in the [contract guide](../README.md); these older examples do not define the live integration.

| File | Scenario |
|---|---|
| `analysis_response.supported.json` | In-scope claim; complete observations; predicate holds → `SUPPORTED` |
| `analysis_response.refuted.json` | Same evidence; opposite predicate → `REFUTED` |
| `analysis_response.insufficient.json` | In-scope claim; a required observation is missing → `INSUFFICIENT_EVIDENCE` (`MISSING_OBSERVATIONS`) |
| `analysis_response.out_of_scope.json` | Causal claim → `out_of_scope`, verdict `null` (`CAUSAL_METHOD_REQUIRED`), HTTP 200 |
| `error.422.json` | Invalid request body |
| `error.503.json` | System not ready for real analysis |

The canonical frontend accepts live v0.9.0 argument responses for Single claim. The current graph/execution/result examples are in `tests/fixtures/jev/responses.json`; older fixtures here preserve their historical contract context. Its explicit discussion/screenshot demos use `apps/web/demo/`; the removed legacy fixture-mode switch is no longer used. These contract fixtures remain test evidence, never a live API fallback. Frontend checks verify that calculations cite observations in the same response (REQ-VER-002).
