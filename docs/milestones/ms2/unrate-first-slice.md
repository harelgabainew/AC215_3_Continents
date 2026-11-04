# UNRATE first slice: implementation and validation

> **Historical first slice — October 15, 2026.** The one-series scope, original uncommitted/review status and absence of a trained model describe this early record. The [current architecture](../../architecture/current-technical-architecture.md) and [later compositional integration](../../../golden_dataset/integration-report-2026-10-18.md) describe the broader implemented system. The original base hash, observations and test results below are unchanged.

Implemented locally on 2026-10-15 in branch `feat/unrate-first-example`, based on
`0c7cf58514566a8cb7ca13f34edb29044b4db818`. Changes are not yet committed or
reviewed by Martin/Pam. This is evidence for the bounded first slice, not a claim
that all MS2 work or trained-model acceptance is complete.

## What runs

1. `services/rag_api/ingest.py` obtains UNRATE metadata from the official FRED API.
2. Martin's cleaner/document builder and pinned EmbeddingGemma 2 encode it into Chroma.
3. The analysis API requests candidates over HTTP from Martin's `POST /search`.
4. `ml/.../inference/grounding.py` requires a complete match to the supported wording
   and creates a ClaimSpec only when UNRATE is present in the compatible candidate set.
5. `services/api/.../observations.py` calls FRED's official observations endpoint
   for the specified span and retains only the two exact monthly endpoints.
6. `verification/quantitative_verifier.py` checks dates, units, geography, frequency,
   seasonal adjustment and retrieval provenance, then compares Decimal values.
7. The React page displays the interpretation, verdict, values, difference in
   percentage points, source link, acquisition time and FRED realtime interval.

No trained classifier is included. No observation snapshots or persisted user
claims are used. The metadata index and model cache are persistent Docker volumes.
The recorded response below is an explicit development artifact.

Versions: contract `0.2.0`; catalog `unrate-1`; parser `unrate-rules-1`;
verifier `monthly-points-1`; embedding revision
`914f7f89142e33e77833254d9c9b90c3cef7303b`.

## Recorded real result

[unrate-live.json](evidence/unrate-live.json) contains full responses obtained
through http://127.0.0.1:5175, including real retrieval scores and FRED provenance.

| Claim predicate, May -> June 2024 | Observations | Result |
|---|---|---|
| Increased | 3.9% -> 4.1% | SUPPORTED |
| Decreased | 3.9% -> 4.1% | REFUTED |
| Unchanged | 3.9% -> 4.1% | REFUTED |
| ?Unemployment improved last year.? | No numbers fetched | Abstention with explanation |

The difference is exactly `4.1 - 3.9 = 0.2 percentage points`.
FRED can revise historical values; the live test verifies returned values and
arithmetic instead of assuming these observations will remain unchanged.

## Validation

| Command/check | Result |
|---|---|
| `docker compose --profile test run --build --rm api-tests` | 107 passed |
| `docker compose --profile test run --build --rm rag-tests` | 25 passed |
| Frontend `npm test` | 28 passed, including rendering the recorded live response |
| Frontend `npm run build` | TypeScript and production build passed, locally and in Docker |
| `python scripts/smoke_test.py` | Real retrieval, FRED, three predicates, exact arithmetic and abstention passed through web proxy |
| Opt-in `pytest -q tests/e2e` | 1 passed against the recreated Docker stack |
| `docker compose down`, then `docker compose up --build -d --wait --wait-timeout 180` | All three services healthy; ingestion exited 0 and reused the persisted one-series index without writing |

The API and RAG suites overlap on the eight original metadata/cleaning tests;
their counts should not be added as unique tests. Dependency deprecation warnings
from Starlette/Chroma do not affect the passing results.

Automated UI validation is component rendering plus production bundle/type checks.
The live end-to-end check exercises HTTP through the web proxy; it does not
claim a browser-driven click or visual layout test.

See [test commands](../../../tests/README.md) for the opt-in pytest end-to-end
entrypoint and rerun instructions. The GitHub Actions workflow runs offline
container tests and the web build; it has been added but not yet run on GitHub.

## Limits and next work

Support is intentionally limited to UNRATE and two explicit monthly periods in
chronological order. Full month names and YYYY-MM work. Missing values abstain.
Negation, annual/relative dates, magnitudes, causal or subgroup claims and other
series are not interpreted.

Next expansion should add a reviewed catalog definition, unambiguous grounding
rules, numerical policy, negative cases and a real recorded example together.
Training and held-out evaluation are separate work; this rule baseline is not
evidence of trained-model quality.
