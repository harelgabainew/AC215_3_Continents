# One-request terminal trace for the MS3 demo

## Live deployed-website watch (no clipboard)

Start this command **before** submitting a new claim:

```powershell
python scripts/trace_analysis.py --live
```

Then submit once on the deployed website. The viewer polls Cloud Logging every
five seconds for events after startup, selects the first Jev `count` completion,
and follows that correlation ID across services. Compare the printed ID with
the browser's `X-Request-ID`, especially if other people use the website concurrently.
Requests that fail before their first Jev completion are not automatically selected.
Cloud ingestion can delay or omit events from the capture window; this is polling,
not an instrumented distributed trace. The viewer stops 15 seconds after observing
`argument_completed` and offers short/full/both save choices. Ctrl+C also stops
and offers saving. An observed completion is not proof of a supported verdict or
ERE success: show the final JSON and evidence panels in the browser. Full input,
model answers and FRED values are not all present in the existing logs.

Requires a Google Cloud CLI login with project log access. On Windows, the script
launches the installed SDK's Python entrypoint directly to preserve filter quotes.
This mode never reads the clipboard or replays the saved response. The options
below remain available for a separate, completed-response walkthrough.

Run from the repository root. This standard-library Python script reads the
browser's completed `analyze` response and retrieves matching service logs.
It **does not submit a second request**, modify services or enable a reranker.
No Python dependency installation or API token copying is needed.

## Hosted website: one command after copying the response

Once on this computer, authenticate Google Cloud CLI with an account that can
read the project's logs (`gcloud auth login`). Website sign-in and CLI log access
are separate. The default project is `the-antagonist-513806`; override with
`--project PROJECT_ID` if the deployment changes.

1. Keep DevTools **Network** open and submit the argument in the website once.
2. Select the completed **analyze** request, right-click it, and choose
   **Copy > Copy response**. Copy the JSON response, not cURL, headers or a HAR.
3. In the terminal, run:

```powershell
python scripts/trace_analysis.py
```

If copying the command replaced the response on your clipboard, leave the script
open: it now prompts you to copy the response again and press Enter to retry.
Do not copy another terminal command between copying the response and pressing
Enter. Empty or invalid clipboard content is diagnosed before any log lookup.

The default input is the Windows clipboard. The script finds `argument_completed`
by the response's `analysis_id`, resolves its correlation ID, and queries matching
Cloud Run logs across services. It refuses mismatched or ambiguously reused IDs.
It prints input, argument extraction, statement execution, RAG search results,
reranker comparisons when logged, typed checks, selected series, FRED observations,
calculations, factual verdicts, relationship gates, ERE context, chronological logs,
and the complete parsed response JSON. Output groups stages for teaching; the
timeline shows actual event order (Jev and retrieval can interleave per statement).

To save the same report to a new file:

At the end of an interactive run, choose `1` for a short presentation report
(`end to end run.txt`), `2` for full evidence (`end to end run full.txt`), `3` for
both, or `0`/Enter to skip. Both files are saved in the repository root.
If a selected file exists, the prompt explicitly asks to replace it. This also works
when cloud logs fail; the saved report preserves the partial-evidence label.
The full evidence file includes the full response even when `--compact` shortens terminal output.
An explicit `--output` saves directly without the prompt:

```powershell
python scripts/trace_analysis.py --output ms3-live-trace.txt
```

The report contains the submitted argument and returned evidence. Review it before
sharing. The script never reads request headers or copies authentication tokens.
It refuses to overwrite an existing report. Use `--compact` to omit the repeated
full JSON at the end. The displayed analysis time identifies when the request ran;
a current log lookup does not make an old copied response a fresh execution.

## Local Compose or saved response

For a request submitted through the running local Compose website, copy its response
and run:

```powershell
python scripts/trace_analysis.py --local
```

This reads this repository's Compose logs, keeping only correlated structured logs.
Nginx's plain access logs are not falsely associated with the request. It does not
start containers. If the JSON is in a file instead of the clipboard:

```powershell
python scripts/trace_analysis.py --response path/to/analyze-response.json
```

The default log lookback is one hour. For an older request use `--freshness 7d`.
Logs can arrive after the response; retry the same command after a short delay.
Missing permissions, missing logs, timeout, or correlation mismatch produce a nonzero exit
and **do not silently fall back to another request**. The script still prints the
copied response as **PARTIAL RESPONSE ONLY - service log lookup FAILED**, with no
uncorrelated logs included. Cloud queries retrieve newest first with the freshness
window; matched events are then sorted chronologically for display. `--request-id ID` optionally
cross-checks the response's `X-Request-ID` header. If log access is unavailable,
`--response-only` prints a clearly labelled partial view without hop evidence.

## What to say and show

“I submitted this argument once in the UI. This response's analysis ID locates
the completion event, and its request ID links the service logs. Here are Jev's
statements, the retrieved series, the structured calculation, the actual FRED
observations and the deterministic verdict. Where eligible, the factual gate
allows a separate frozen ERE report.”

Keep the UI beside the terminal and show the same subclaim verdicts and evidence
panels. The terminal cannot independently prove browser rendering, outbound network
payloads, or every internal call. Its evidence consists of the copied response and
available correlated application logs, not a new distributed tracing instrument.
Jev stage logs contain names/timing/usage, not all raw model answers. FRED provenance
and calculations are in the response, not a wire capture of provider traffic.

Actual architecture and evidence limits:

- Hosted: Firebase UI calls Cloud Run API directly. Nginx belongs to local Compose.
- `search_completed.results` is logged **after** the reranker hook. Original candidate
  order is available only when the ranking comparison event includes `original_order`.
- An active reranker can keep the order unchanged. Shadow proposals are not applied.
  Missing comparison events are reported as unobserved, not proof of disabled mode.
  Ranking scores are relevance scores, not truth probabilities.
- The November 11 cloud record had reranking disabled. This viewer does not enable
  it; showing active trained reranking requires an appropriately configured deployment.
- Jev extracts and interprets; deterministic code decides factual results. There is
  no final generative Jev synthesis stage in this implementation.
- ERE serves a frozen in-sample predictor-selection report after eligible passed
  gates. It does not retrain during the request or establish causation.

A historically successful local ERE input to try (fresh success is not guaranteed):

> CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.

This is explicit monthly CPI growth, not year-over-year inflation. Inspect both
factual results and the returned `ere_status`; do not claim ERE ran unless the
response confirms completion. Exact series identifiers may retain their ranking.

## Offline rehearsal and validation

This command deliberately replays **November 11 recorded evidence**, not production:

```powershell
python scripts/trace_analysis.py --response docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/analyze-response.json --logs-file docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/request-trace-logs.json --compact
```

The recorded one-claim example has no ERE relationship and no ranking comparison
event. That is correctly displayed as a limitation. Offline tests cover correlation,
rejection of mismatched/reused IDs, recorded ERE rendering, and unchanged ranking:

```powershell
python -m unittest scripts.test_trace_analysis -v
```

These tests validate the viewer, not live providers, deployment readiness or UI behavior.
