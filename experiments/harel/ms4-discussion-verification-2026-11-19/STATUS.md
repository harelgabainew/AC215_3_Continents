# MS4 progress table

Maintained during the November 19 experiment. Local work only. No cloud deployment
or production discussion integration is claimed. Historical rows summarize prior
evidence; current results will be linked below as they are produced.

| Step | Implication for the system | Integration / status |
|---|---|---|
| Evaluation improvements | Independent arithmetic and result/gate integrity checks | Integrated into maintained local evaluation tooling; completed earlier |
| Narrow `last month` fix | Anchor that explicit phrase to the request reference date | Integrated in local runtime and tested with real Jev/FRED; no cloud deployment |
| Quality monitoring | Prototype retrieval, verification, error and latency measures | Experimental; no deployed dashboards or alerts |
| Discussion architecture | Supplied authors, shared evidence, supporting/opposing roles and arbiter | Case roles and arbiter implemented experimentally below; production integration and discussion UI remain planned |
| Discussion V1 / V2 | Baselines for classification and attribution | Preserved experiments |
| Broad V3 | Extra review lost valid source spans | Rejected; negative evidence preserved |
| Narrow V3b | Recovered 83/83 expected spans in authored development cases; three extras and stance errors remain | Preferred experimental extractor; not integrated |
| **1. Dated discussion examples** | Freeze explicit economic claims and non-factual controls before inference | **Completed: two discussions, ten sources, twelve expected mentions; [freeze](dataset-manifest.json)** |
| **2. Verification handoff** | Preserve author/source/claim IDs while reusing existing RAG/FRED verification | **Completed experimentally: 12/12 spans, 8/9 main-run expected numeric verdicts attached; failed source succeeded in separate retry** |
| **3. Separate stance and fact display** | A supporting comment can still be factually false; uncertain states stay visible | **Completed: two [live reports](results/live-01/c01/REPORT.md), quote/emoji/opinion/ambiguity retained; no production UI** |
| **4. Baseline comparison and ERE** | Compare separate fresh single-person calls; keep ERE behind a passed compatible relationship | **Completed experimentally: 7/7 comparable pairs match (5 decisive, 2 abstaining); 16/16 calculations audited; completed, blocked and separately unsupported ERE observed** |
| **5. Three final-report scenarios** | Test popular falsehood, improvement versus recovery, and competing policy values; preserve all contributions | **Frozen and executed: [active inputs](../ms4-discussion-synthesis-2026-11-19/inputs-v2/cases.json); 3 discussions / 15 sources; original freeze preserved** |
| **6. Complete discussion record** | Keep the full main target, every source, checked facts, errors, opinions, reactions and uncertainty | **Completed experimentally: all 15 sources retained; [independent evidence audit passed](../ms4-discussion-synthesis-2026-11-19/audit-evidence-01.json)** |
| **7. Generation capability and case roles** | Two roles receive identical evidence and explain their side's strengths and weaknesses | **Implemented and run experimentally: all six case-agent outputs passed structure; semantic problems remain** |
| **8. Three generated final reports** | Represent all substantive positions and assess their factual and reasoning support | **Completed: [three real drafts with review notes](../ms4-discussion-synthesis-2026-11-19/REVIEW.md); all three need semantic revision before integration** |
| **9. Synthesis evaluation and review** | Check source coverage, ownership, citations/numbers, target preservation, reasoning, latency and failures | **Completed assistant evaluation: 146 offline tests and integrity audits passed; all nine roles reviewed; user review pending** |

## Update record

- Started: read current architecture and API; confirmed discussion is still HTTP 501.
  The experiment will call the existing single-person endpoint per source, retain
  verbatim text, and bind by exact spans rather than reused `C1` identifiers.
- Local API liveness and Compose health observed. This alone is not live-provider
  validation. No request has yet been made by this new experiment.
- Dataset and [protocol](PROTOCOL.md) frozen before inference. Added exact binding,
  ownership holds, source-scoped evidence references, explicit unmatched records,
  and separate relationship context. Independent source review identified two
  comparison gaps: empty-result parity and relationship direction. Both are now
  represented explicitly in the comparison implementation before live execution.
- Offline validation: 39 checks pass. Added explicit contract version, scoped IDs,
  wrong source/time rejection, quote/ownership holds, semantic relationship
  comparison, and separate counts for abstentions versus decisive facts. Runner
  review also tightened frozen dataset validation, response/token caps, saved
  scoring inputs, and log-collection error handling before real calls.
- Live run in progress: first discussion produced exact-bound false supporting
  and true refuting comments, an opinion with no numerical verdict, and an emoji
  with no extracted assertion. Its main post returned dependency HTTP 503 in both
  independent calls. In the second discussion, both fresh calls completed ERE for
  the compatible argument and blocked ERE for the false CPI premise. No retries
  or edits to frozen inputs have been made.
- Main run finished: [evaluation](results/live-01/evaluation.json) records 16 API
  requests (14 successful, two FRED connection failures), 12/12 exact mentions,
  no extra spans, 9/10 source stance matches, and 16/16 independently audited
  calculations. Seven comparable pairs agree, including five with numerical
  verdicts and two abstentions. One pair remains unscored. The incompatible
  profile example was blocked by `joint_relation_C1:marker` uncertainty before
  profile evaluation. A separate bounded follow-up will preserve this outcome,
  retry the failed post and test the same incompatible metrics without an
  agreement prefix. Its results will not replace the main-run denominator.
- Follow-up finished: four additional API calls succeeded. The failed post now
  returns REFUTED in both fresh calls. The separately frozen unprefixed control
  passes its factual gate and receives ERE unsupported in both calls. Original
  failures and uncertainty remain untouched. See [findings](FINDINGS.md).
- Expanded offline suite: **58 tests pass**, including response/request/token
  bounds, frozen evaluation inputs, label isolation and dependency-error handling.
  Main-run evidence audit passed: 176 files, 39 snapshots, all 28 raw Jev requests
  and decoder outputs, all successful API responses, saved reports and arithmetic
  were checked. Outside-folder changes and exported credentials were not found.
- Final follow-up audit passed: 74 evidence files, 41 snapshots, four successful
  API responses, three new classifier calls, two fresh comparison pairs and all
  six returned calculations verified. Both audits found **5,896 files outside
  this experiment unchanged**, along with the tracked diff. No exported actual
  Jev/FRED credential values were found. See [diagnostic audit](audit-diagnostic-01.json).
- User clarified that the final report must summarize false, unresolved and
  non-checkable contributions as well as supported facts. Supporting/opposing
  case roles must distinguish expressed position from defensibility. User then
  selected all three illustrative chat reports for the next experiment. Their
  inputs and review criteria are now frozen in the [new synthesis experiment](../ms4-discussion-synthesis-2026-11-19/PLAN.md).
  All three inputs validate against V3b limits. No new model calls or generated
  reports have occurred in this step. The original wording and any missing dates
  remain visible; future execution must not silently fill them from another case.
- Steps 2-5 implementation started after user authorization. Corrected an emoji
  encoding problem in a separately frozen inputs-v2 dataset before calls; original
  freeze preserved. Cloud generator credentials need interactive reauthentication,
  so the experiment uses an already installed local Qwen2.5 14B instruction model
  via loopback-only Ollama. No new model download or production change. A real
  small generation probe preserved sources and no-checked-facts uncertainty.
- Real Jev/API evidence execution retained all 15 sources and their complete
  targets. Missing dates and exact-span binding gaps remain unresolved rather
  than being replaced with the earlier illustrative answers. Real generation of
  both cases and the arbiter has started; numerical/status/citation safeguards and
  the original full target are checked outside the generator.
- Independent evidence audit verified 223 files, 45 snapshots, all 41 classifier
  calls, 13 successful API requests and all 15 sources/16 mentions. Actual outcomes
  were one numerical verdict, six clarification outcomes and seven skipped
  statements; two mentions remain unmatched. The generic prices claim is unresolved,
  not refuted. Logs contain eight searches and seven active reranking events;
  this is execution evidence, not retrieval-accuracy acceptance.
- Generation trials are preserved: reports-01 hit a local grammar repetition
  limit; reports-02 produced a real general-model case but failed a source-ID
  reference check; reports-03's smaller model also produced semantic errors,
  including presenting unresolved commenter numbers as checked data. Those
  results were rejected. The next explicit contract version checks unique complete
  source-ID coverage independently of presentation order; the renderer joins by
  IDs. Prompt refinements preserve numerical provenance, and exact token-count
  probing will reduce unnecessary CPU context allocation without silent truncation.

## Current decision

Finalized the three-example synthesis experiment on November 20. The completed
reports-05 run has nine first-attempt structural passes, zero repairs/truncated
reports, and 45/45 source entries across roles. Its 18 local provider calls include
nine separate context probes; elapsed run time was about 26.2 minutes. The final
audit verified 176 generation evidence files and all 223 upstream files unchanged.
All three assembled reports need revision: unresolved assertions are sometimes
promoted, attribution/qualifiers are inconsistent, and the normative policy case
is sometimes treated as needing a numerical truth verdict. The arbiter repeated
some case-agent errors. These are development findings, not held-out accuracy.

The current renderer now shows withheld relationships even without bound claims
and scopes repeated link IDs by source. A regression test covers the fix. Review
copies add that complete diagnostic table before the unchanged original report;
no raw model output or historical report was rewritten.

The latest synthesis run uses one exact citation registry and contributions keyed
by source. Stance and factual-status fields are deterministic display metadata
from the immutable record; the model generates analysis and citation choices.
This explicit contract correction follows preserved reference-consistency
failures in reports-04. It does not repair or retroactively accept those outputs,
and it does not turn schema success into semantic approval.

The original handoff tasks and the three-example synthesis implementation/run/
assistant review are complete as experiments. **No discussion functionality is
integrated into production.** Next review the report format, address the observed
semantic errors, and test safe reply-context resolution on a separately frozen
challenge set. The discussion UI, production integration, broader held-out
validation and actual user approval remain pending.
