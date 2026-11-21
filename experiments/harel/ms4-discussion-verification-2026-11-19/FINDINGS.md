# Discussion verification results

November 19, 2026. All four requested steps are implemented and exercised **inside
this experiment**. The existing application is unchanged. The wrapper calls the
local single-person API once per selected source, retains exact author/source/span
identity, and presents facts separately from stance and relationship context.

## Main run: keep this denominator

[Frozen inputs](cases.json), [protocol](PROTOCOL.md),
[full evaluation](results/live-01/evaluation.json),
[independent evidence audit](audit-live-01.json).

| Measurement | Observed result | Interpretation |
|---|---|---|
| Discussions / supplied sources | 2 / 10 | Agent-authored targeted development examples |
| Expected proposition spans | 12/12 recovered; 0 extras | Includes opinion, quote and missing-context controls |
| Source stance | 9/10 authored expectations matched | Missing-context denial was labeled refutes instead of unclear |
| Classifier partial sources | 6/10 | Uncertainty flags remain visible; these are not certified interpretations |
| Expected numerical verdicts attached | 8/9 | One source had a FRED connection error in both API calls |
| Fresh single-person API requests | 16: 14 successful, 2 HTTP 503 | No automatic retries; errors retained |
| Comparable source pairs | 7/7 agree | Five contain decisive facts; two are matching abstentions/no-result outcomes |
| Unscored comparison pairs | 1 | The two failed requests for the same root post |
| Independent numerical audit | 16/16 verdicts and displayed calculations agree | Eight returned fact checks, each executed in both arms |
| Correlated local logs | 209 | 169 API, 36 RAG, 4 ERE; no collection error |
| Experimental classifier usage | 28 Jev calls, 71,765 input and 10,250 output tokens | Does not include additional Jev usage inside the API |

The logs identify both initial failures as FRED `ConnectError`, not numerical
refutation. Factual parity compares two separate live analyses with identical
source text and time context. Both use the same existing verification engine;
this measures preservation by the wrapper and repeated-run stability, not the
accuracy of two independent algorithms.

## What the report demonstrates

Read [discussion 1](results/live-01/c01/REPORT.md) and
[discussion 2](results/live-01/c02/REPORT.md).

| Supplied contribution | Comment stance | Independent factual result / handling |
|---|---|---|
| Agreement that UNRATE rose, May to June 2020 | Supports | REFUTED: 13.2 to 11.0 |
| Disagreement, saying UNRATE fell over those months | Refutes | SUPPORTED: 13.2 to 11.0 |
| Preference for lower unemployment | Neutral | Engine skips a non-numerical opinion; no factual verdict |
| Thinking emoji | Unclear | No extracted proposition or API request |
| Reported CPI quotation without endorsement | Neutral speaker; supporting quoted content | Ownership held; no verdict attributed to reporting speaker |
| "That did not happen there" | Model selected refutes; expected unclear | Context remains unresolved; engine skips, no numerical verdict |

Exact joins recovered every expected source mention. API-local `C1` IDs are scoped
by discussion/source/analysis; a source is never joined to another author's result.
The report does not turn the number of repeated comments into evidence strength.

## ERE remains a separate stage

| Case | Facts | Main-run factual gate / ERE | Separate follow-up |
|---|---|---|---|
| CPIAUCSL rises more than 0.4%, therefore UNRATE falls | Both supported | Passed / completed in both arms | No retry needed |
| CPIAUCSL rises more than 2%, therefore UNRATE falls | Premise refuted; conclusion supported | Failed / blocked in both arms | No retry needed |
| UNRATE falls, therefore June UNRATE is below 12% | Both supported | Unresolved / blocked in both arms: `joint_relation_C1:marker` uncertainty | Removing the agreement prefix in a new frozen control yielded passed / unsupported in both arms |

The completed report is the existing frozen in-sample selection result: 302
observations, three selected lags, CPI not retained, with run/snapshot/report
identities preserved. Its CPI values were 255.802 to 257.042, a 0.48475% increase;
UNRATE was 13.2 to 11.0. This does not establish causation or the relationship's
direction and does not overwrite either factual verdict.

The prefix-sensitive case is useful negative evidence: supported facts do not
bypass extraction uncertainty. The separate control reaches the next boundary,
where the existing ERE adapter correctly rejects incompatible metrics. Neither
gate nor profile rules were changed to obtain these results.

## Separate targeted follow-up

[Pre-call protocol and inputs](results/diagnostic-01/protocol-and-inputs.json),
[summary](results/diagnostic-01/summary.json),
[retried post](results/diagnostic-01/retry/REPORT.md),
[unsupported-profile control](results/diagnostic-01/control/REPORT.md).

Four additional API calls succeeded. The original failed post, using its saved
classification/routing plan and unchanged request, returned REFUTED in both fresh
calls. The new unprefixed control returned two SUPPORTED facts, passed its gate
and received ERE `unsupported` in both calls. The new control had a fresh V3b
classification; its input and diagnostic hypothesis were saved before calls.
The separate [diagnostic audit](audit-diagnostic-01.json) verified all four API
responses, both comparison pairs, all six numerical calculations, three fresh
classifier calls and 58 correlated log events, with no audit discrepancies.
These are separate targeted diagnostics. **The main run remains 14/16 successful
requests, 8/9 attached expected factual verdicts and one unscored source pair.**

## Limits and next decision

- The ten-source dataset is authored development evidence, not independent,
  human-reviewed accuracy. Stance toward a whole post remains partly ambiguous.
- These numeric claims use explicit FRED IDs. RAG lookup is observed, while all
  16 selected-series records in the main run say reranking `skipped`. This is not
  a semantic retrieval/reranker quality experiment or evidence of changed ranking.
- Missing-context reference resolution across speakers is not implemented.
  Neither `complete` nor a 0.65 ownership choice threshold establishes accuracy.
- The report is local Markdown/JSON, not a production discussion UI. There are no
  supporting/opposing case-builder agents or arbiter yet. No cloud deployment,
  model training, shared-contract change, commit or push occurred.
- Strict span matching can withhold otherwise valid results if the extractors
  select different boundaries. The tests cover that outcome; this small live set
  does not establish that mismatches are absent in broader discussions.

Next: human-review stance/target and ambiguous-reference policy, then freeze a
broader held-out discussion set containing mixed quotations, reply targets and
paraphrased metrics. Resolve the measured uncertainty/coverage gaps before
promoting this handoff or building case agents on its output. Keep the experiment
as the reviewable candidate until that integration decision is made.
