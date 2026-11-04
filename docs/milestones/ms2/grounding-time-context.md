# Grounding: reference time and broader wording

> **Historical grounding release — October 17, 2026.** Contract 0.6.0 and instructions to retrain optional selector/verdict models below belong to this release. Those models were later [retired](../../research/retired-models.md); current grounding is rule based and the trained MiniLM model reranks RAG candidates. Use the [current API guide](../../../services/api/README.md), [contracts](../../architecture/contracts.md) and [active-reranking record](reranker-active.md) for the later state. Preserve the original versions and validation evidence below.

This extends the bounded single-claim interpreter without an LLM, new verdict authority or automatic nearest-date substitution. Contract version: `0.6.0`; parser: `fred-calculation-rules-4`; catalog policy: `fred-calculations-4`.

## Request and response

`AnalyzeRequest.time_zone` accepts an IANA zone (default `UTC`). The frontend supplies the browser zone. Optional `reference_date` must be a valid `YYYY-MM-DD` date; the input screen exposes it for historical quotations. The backend captures one timezone-aware timestamp before retrieval, derives the local reference date unless overridden, and returns both in `AnalysisResponse.time_context`. Rechecking in the result editor preserves the reference date and zone.

`ClaimSpec.resolved_periods` records each parsed expression, start/end dates and granularity, including ranges that cannot yet be verified. `temporal_issue` explains date/frequency/aggregation ambiguity. The evidence drawer displays these fields. A reference date anchors language only: observations still come from currently published FRED data, potentially revised. It does not implement historical-vintage verification.

## Supported wording and boundaries

- Verbs: increased/decreased, rose/fell, went up/down, unchanged/stayed the same. Higher/lower comparisons accept `is` or `was`, `in` or `on`.
- Dates: ISO, full/abbreviated month names, `October 19, 2023`, `19 Oct. 2023`, and monthly/year expressions where the series and explicit aggregation permit them.
- Relative expressions: today, yesterday, N/seven days ago, this/last month or year, this/last week, and the last N/seven days.
- Weeks start Monday. Last week is the previous complete Monday–Sunday. Last N days means the N complete local calendar days before the reference date; it excludes the current partial day. It is not the same as last week.
- Week/rolling ranges are resolved but abstain until the user specifies exact observation dates. There is no automatic weekly mean, last-business-day choice or end-of-week comparison. A single period such as “rose last month” also needs the comparison baseline.
- Monthly series do not accept “today” as their latest published month. Current incomplete periods, invalid calendar dates, unsupported annual aggregates and future periods abstain. Missing observations remain missing; the client never substitutes another date.
- Reviewed Treasury aliases select DGS30, including “30-year Treasury yield.” The trained selector remains limited to its original three series; the Treasury alias uses rules even when the selector is enabled.
- Negation, causal additions, unreviewed population/adjustment qualifiers, unrestricted synonyms, latest-available selection and new inequality operators remain unsupported. Percent and percentage-point meanings stay separate.

## Code and checks

`ml/src/antagonist_ml/inference/time_resolution.py` handles calendar expressions and series-frequency checks. `grounding.py` handles sentence forms and series selection. The API pipeline supplies the captured context; `periods.py` still expands validated interpretations into exact observation dates. Shared contracts validate dates/zones, using pinned `tzdata` for platforms without an IANA database.

Run focused offline checks:

```powershell
uv run --project services/api --locked python -m pytest -q tests/unit/test_time_grounding.py tests/unit/test_grounding.py tests/integration/test_analysis_pipeline.py tests/contracts
```

Run real retrieval/FRED examples before replacing the running application:

```powershell
uv run --project services/api --locked --env-file .env python scripts/smoke_grounding_time.py --in-process
```

After updating the stack, run the same checks through Nginx:

```powershell
uv run --project services/api --locked python scripts/smoke_grounding_time.py
```

The script checks interpretation and independently recomputes direction from returned observations. It includes the original Treasury sentence, historical today/yesterday, last-month and annual claims, weekly/monthly ambiguity, and an unavailable Saturday. Reports under `artifacts/grounding-time/` are dated test evidence, never runtime fallback data. These cases are development checks, not independent accuracy evaluation.

## Compatibility

Deploy the API and generated frontend consumer together. Old configured model artifacts intentionally fail the catalog-policy compatibility check; retrain both optional models against the new policy rather than editing artifact hashes. Training commands are unchanged. Preserve earlier artifacts before replacement. The metadata fingerprint and chunking policy are unchanged, so the existing Chroma index does not require rebuilding; restart the RAG service to load the added alias configuration.

The historical reference-date control changes the input screen intentionally. Existing review/map/drawer/Perspectives layouts and demo behavior remain; only input screenshot references should change for this control.

## Validation recorded October 17, 2026

Implementation branch: `feat/grounding-time-context`. The local Docker application at `http://127.0.0.1:5175` was updated after isolated validation. This is a development integration, not a milestone submission or independent accuracy benchmark.

- API Docker suite: 3,260 passed. It covers contracts, grounding, verification and pipeline integration. One existing Starlette/httpx deprecation warning remains.
- Frontend build checks: generated-contract consistency, formatting, lint, TypeScript, 65 unit/render tests and production build passed.
- Browser checks: 16 passed on Linux and 16 on Windows (eight workflows at desktop/mobile sizes). Only the four input-screen baseline images changed; other screen baselines passed unchanged.
- Isolated production HTTP test: passed through Nginx and the real API/verifier with explicitly synthetic external sources; it now checks historical relative dates and reference preservation on edits.
- Nine real retrieval/FRED checks passed before integration, with the replacement models in a separate API instance, and again through the integrated Nginx proxy. The natural-language unemployment case exercised the trained selector; the reviewed Treasury alias exercised rules. Numerical verdicts remained deterministic.
- A real browser submission of the Treasury today example passed through the integrated stack, displayed its resolved date and time zone, and produced no page errors.

Representative live results (observations fetched October 17; historical anchors do not select historical data vintages):

| Claim | Reference date | Interpretation and result |
| --- | --- | --- |
| The 30-year Treasury yield was lower on October 19, 2023 than on October 19, 2022. | Not needed for these explicit dates | 4.15% to 5.11%; **refuted** |
| DGS30 rose from 18 Oct. 2023 to today. | 2023-10-19 | October 18 to October 19, 5.00% to 5.11%; **supported** |
| The U.S. unemployment rate went up from May 2024 to last month. | 2024-07-15 | May to June 2024, 3.9% to 4.1%; **supported** |
| DGS30 rose last week. | Submission date, 2026-10-17 | October 5–11 resolved; **needs clarification** about the comparison |
| UNRATE is higher today than last month. | Submission date | **Needs clarification**: monthly data cannot establish a daily observation |
| DGS30 rose from 2023-10-13 to 2023-10-14. | Not needed for these explicit dates | **Insufficient evidence**: Saturday observation unavailable; Friday was not substituted |

Local reports and screenshot: `artifacts/grounding-time/live.json`, `live-models-before-integration.json`, `live-integrated.json` and `live-browser.png`. These are ignored generated artifacts. The rerunnable script is versioned.

Both optional models were retrained for the new catalog policy using the existing training commands. Active local versions are `linear-series-f5e890a97928f426` and `tree-verdict-6f08b3d5e86f72f5`; previous artifact directories are preserved under `artifacts/grounding-time/previous/`. Training evaluations remain synthetic development evidence. The existing Chroma data volume was reused.
