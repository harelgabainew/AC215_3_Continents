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
| **2. Verification handoff** | Preserve author/source/claim IDs while reusing existing RAG/FRED verification | **Implemented experimentally; 39 offline safeguard tests pass; live check starting** |
| **3. Separate stance and fact display** | A supporting comment can still be factually false; uncertain states stay visible | **Report renderer implemented; awaiting measured outputs** |
| **4. Baseline comparison and ERE** | Compare separate fresh single-person calls; keep ERE behind a passed compatible relationship | **Live execution starting; no outcome claimed yet** |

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
