# AI economy presentation example — December 12, 2026

Local development and real-provider validation on main baseline
`00094b1e746faf21abee816003dd487b24a7db64`. This record does not establish
cloud deployment or general model accuracy. The original working checkout and
its uncommitted research remain untouched.

## The discussion

**AI boom: better jobs or bigger bills?** The main post proposes accelerating
U.S. AI adoption. Four explicitly fictional participants discuss different
priorities:

| Participant | Position | Angle |
|---|---|---|
| Maya, startup founder | Support | Productivity and output per hour |
| Leo, economist | Support | Employment and retraining |
| Nadia, worker advocate | Oppose | Worker protection |
| Owen, household advocate | Oppose | Electricity costs and affordability |

The example uses absolute dates and a December 12 reference date, so it does
not silently turn into a claim about a later month's economy. The introductory
card appears only for the unchanged bundled example and disappears when edited.
The text stays editable. Existing saved History entries retain their original
inputs and results; no generated report is hardcoded into the example.

## Source facts

An independent FRED API read and the real pipeline checked these observations
on December 12. These are acquisition-vintage observations, not a guarantee of
the values originally published on each historical release date.

| Comment | FRED series | Observations | Narrow factual statement |
|---|---|---|---|
| Maya | [OPHNFB](https://fred.stlouisfed.org/series/OPHNFB) | Q2 2026: 120.862; Q3: 122.317 | Labor productivity increased |
| Leo | [UNRATE](https://fred.stlouisfed.org/series/UNRATE) | November 2026: 4.0% | The unemployment rate was 4.0% |
| Nadia | [PAYEMS](https://fred.stlouisfed.org/series/PAYEMS) | October: 159,215; November: 159,209 thousand | Payroll employment decreased slightly |
| Owen | [APU000072610](https://fred.stlouisfed.org/series/APU000072610) | November 2025: $0.189; November 2026: $0.194 per kWh | Average electricity unit prices increased |

The payroll change is only 6,000 jobs; it does not establish a jobs crisis.
Unemployment and payroll employment are different measures, so their figures
are not inherently contradictory. Electricity unit prices are not total bills
and are not the electricity CPI. The productivity comparison uses an index
change, not the annualized quarterly growth rate reported in BLS headlines.

For presentation context, the [BLS employment release](https://www.bls.gov/news.release/empsit.nr0.htm),
[BLS productivity release](https://www.bls.gov/news.release/prod2.nr0.htm), and
[Federal Reserve AI evidence paper](https://www.federalreserve.gov/econres/feds/artificial-intelligence-and-the-us-economy-current-evidence.htm)
motivate the topic. These web pages are research references, not extra evidence
silently inserted into the application's report prompt.

**None of these observations proves that AI caused the changes.** The policy
preferences are not factual verdicts. This demo exercises classification,
attribution, retrieval/reranking, typed grounding, FRED verification and the
three generated reports. It is not an ERE demonstration: the example contains
no qualifying explicit statistical relationship, and no causal result is claimed.

## Small pipeline correction found during testing

`discussion/cases.py` previously treated any diagnostic containing `stance` as
uncertainty about the whole speaker. A low-confidence sentence-to-target relation
could consequently remove an otherwise clearly supporting or opposing speaker
from both cases. In the first live trial this left no assigned opposing case.

The correction distinguishes the classifier's documented per-proposition fields
from its overall stance field. The same distinction is supplied in
`discussion/generation.py` and explained in both report prompts. Mixed speakers
still contribute only confident individual points, and unknown or overall stance
uncertainty still withholds assignment. Eight regression cases cover both paths.
No confidence threshold, factual verifier, citation guard, retry policy, contract
schema, trained model or production budget was changed.

## Validation scope

The isolated Docker stack uses real Jev, FRED and Vertex calls, SQLite storage,
and the active deployed reranker artifact `cross-encoder-c870529a20a52977`
(manifest SHA-256 `44c8d0b344fb5fc5efa329214ce43c824f97e55aaa3f143a25802b32c9fcd004`).
The existing `LOCAL_UNLIMITED_DAILY_USAGE=true` development exemption permits
these local tests. Hosted quotas/ledgers remain unchanged; per-job reservation,
ownership and report guards still apply. A separate $5 evaluation ledger bounds
Vertex generation; it does not represent total Jev or infrastructure cost.

Early candidates remain recorded, including a per-job report reservation limit,
ambiguous electricity measures, omitted extraction and uncertain overall stance.
They were not relabeled as successful. The final curated example and a repeat
are evaluated separately from a deliberately false unemployment control.
Testing a curated example is not independent semantic acceptance.

Local artifacts are under `artifacts/ai-economy-demo-20261212/`: submitted inputs,
job JSON, source receipts, validation receipts, exact generation messages and
provider output, budget ledger, and test logs. They are not production imports.

### Observed results

The selected input completed twice through the real HTTP API and local worker:

| Run | Job | Observed outcome |
|---|---|---|
| Selected input | `cc9290d2587fa6e617e693acd6f07a52` | Two supporting and two opposing commenters; four supported, correctly attributed facts; all three Vertex reports completed |
| Identical repeat | `d69b608faa66ab35963dab9c8c4e926a` | Same case membership and factual outcomes; all three Vertex reports completed |
| Deliberately false unemployment control | `c0fb4117ea165c2309af67e4b9bc4c02` | Changed only 4.0% to 6.0%; UNRATE refuted, other three facts supported, all four speakers retained on their original sides, all three reports completed |

The first run took about 173 seconds and the repeat about 183 seconds. Both
remain `partial`: some classification fields are uncertain, and extraction
coverage is incomplete for Nadia/Owen in the first run and Leo/Nadia/Owen in
the repeat. Each of the four intended factual claims was nevertheless extracted,
verified and bound to its speaker. The reports retain unchecked-content limits
and explicitly leave the connection to AI unassessed. These successful
presentation checks must not be described as complete extraction or a reliability
rate for arbitrary discussions.

The false-rate control's supporting report and arbiter explicitly acknowledge
the refutation; they do not turn the incorrect number into supporting evidence.
Its final status also remains `partial`, with Nadia/Owen extraction limits.
This control is separate from the default example and is labeled deliberately
false in the local artifacts. Recorded Vertex generation accounting for the
study is approximately $0.38 across 17 calls, excluding Jev and infrastructure.

The bundled post, comments, date and time zone were compared to both submitted
requests and match exactly. The live browser displayed both cases and opened
Leo's source-specific unemployment receipt. A small display correction also
keeps punctuation out of avatar initials, so `Leo (economist)` displays `LE`.

- The new stance regressions failed on the old implementation (five failures,
  three passes) and pass after the fix. The focused suites passed 243 tests.
- The complete offline API lane passed **5,693 tests**.
- Frontend contracts, format, lint, types, **229 unit/render tests** and the
  production build passed in the locked Docker build.
- The pinned desktop/mobile browser suite passed **156 tests**, with four
  explicitly opt-in live Claim/ERE checks skipped. Those fixture browser tests
  are separate from the real Discussion provider runs above. Desktop and mobile
  input screenshots were visually reviewed; no horizontal overflow was observed.
- The existing dependency audit gate passed: six low/moderate advisories remain,
  with zero unexcepted high/critical findings. No dependency was changed.

Local preview: <http://127.0.0.1:5186/app>. Open the
[recorded selected run](http://127.0.0.1:5186/app?discussion=cc9290d2587fa6e617e693acd6f07a52)
to present without waiting for another provider run. It requires the local stack;
it is not a public link. This follow-up remains on the isolated
`qa/final-submission-2026-12-12` branch (continued from
`demo/ai-economy-2026-12-12`), uncommitted and not pushed or deployed. See the
[subsequent full QA and course review](../milestones/ms5/FINAL_QA_2026-12-12.md).

## Three-minute presentation

1. Open Discussion and introduce the question: "Can people look at the same
   economy and reach different conclusions about AI?" Point to the two voices
   on each side and their distinct priorities.
2. Run the example or open the saved real local result. Show one factual receipt
   from each side, including dates, units and the original speaker. Explain that
   a supported fact does not make that speaker's policy recommendation correct.
3. Open the supporting and opposing cases, then the arbiter. Explain why
   productivity, employment and household costs can all matter without proving
   an AI effect. Keep any partial/unchecked labels visible.
4. If time permits, show the separate false-rate control: a supporting speaker's
   incorrect number should be refuted while their stance remains supporting.

Use the recorded successful result as a presentation fallback for provider
latency. Identify it as a saved real run; do not present it as newly generated.
