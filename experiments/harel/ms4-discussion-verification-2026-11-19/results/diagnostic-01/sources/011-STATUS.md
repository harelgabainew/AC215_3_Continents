# MS4 progress table

Maintained during the November 19 experiment. Local work only. No cloud deployment
or production discussion integration is claimed. Historical rows summarize prior
evidence; current results will be linked below as they are produced.

| Step | Implication for the system | Integration / status |
|---|---|---|
| Evaluation improvements | Independent arithmetic and result/gate integrity checks | Integrated into maintained local evaluation tooling; completed earlier |
| Narrow `last month` fix | Anchor that explicit phrase to the request reference date | Integrated in local runtime and tested with real Jev/FRED; no cloud deployment |
| Quality monitoring | Prototype retrieval, verification, error and latency measures | Experimental; no deployed dashboards or alerts |
| Discussion architecture | Supplied authors, shared evidence, two future case builders and arbiter | Designed; agents and discussion UI remain planned |
| Discussion V1 / V2 | Baselines for classification and attribution | Preserved experiments |
| Broad V3 | Extra review lost valid source spans | Rejected; negative evidence preserved |
| Narrow V3b | Recovered 83/83 expected spans in authored development cases; three extras and stance errors remain | Preferred experimental extractor; not integrated |
| **1. Dated discussion examples** | Freeze explicit economic claims and non-factual controls before inference | **Completed: two discussions, ten sources, twelve expected mentions; [freeze](dataset-manifest.json)** |
| **2. Verification handoff** | Preserve author/source/claim IDs while reusing existing RAG/FRED verification | **Main run complete: 12/12 spans, 8/9 expected numeric verdicts attached; one source had two FRED connection failures** |
| **3. Separate stance and fact display** | A supporting comment can still be factually false; uncertain states stay visible | **First [live report](results/live-01/c01/REPORT.md) generated: supporting/refuted and refuting/supported; opinion skipped** |
| **4. Baseline comparison and ERE** | Compare separate fresh single-person calls; keep ERE behind a passed compatible relationship | **7/7 comparable pairs match (5 decisive, 2 abstaining); 16/16 calculations audited. ERE completed/blocked observed; separate profile control underway** |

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
