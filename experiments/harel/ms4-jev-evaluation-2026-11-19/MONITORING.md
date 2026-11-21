# Monitoring experiment

**Implemented locally, November 19, 2026. Not deployed monitoring.**

`monitor.py` consumes evaluation receipts plus optional correlated structured logs.
It emits aggregate JSON without copying raw claims or credentials. This is a
prototype to review before promoting code into maintained services/monitoring.
It sends no alerts, installs no dashboards and changes no runtime behavior.

## Reproduce

From the repository root, replacing the input/output paths with a completed run:

```powershell
python experiments/harel/ms4-jev-evaluation-2026-11-19/monitor.py --report experiments/harel/ms4-jev-evaluation-2026-11-19/results/live/report.json --output experiments/harel/ms4-jev-evaluation-2026-11-19/results/live/monitoring.json
python -m unittest discover -s experiments/harel/ms4-jev-evaluation-2026-11-19 -p test_monitor.py -v
```

The output file must be new. Optional `--logs FILE.jsonl` accepts plain JSON lines,
Compose service prefixes or Cloud Logging `jsonPayload` wrappers. Events are
included only when `correlation_id` matches a request ID in the input report.
Capture API/RAG/ERE logs from the actual run interval; missing logs are unknown
coverage, not evidence that a stage had zero failures. The parser counts rejected
lines. A Cloud JSON array must first be converted to one object per line.

## What is measured

| Measurement | Evidence / meaning |
|---|---|
| HTTP and scoring failures | All attempted requests stay in the denominator |
| Extraction/interpretation/arithmetic/routing checks | Annotated reference fields in evaluator scores; current challenge labels are agent-authored, not human-reviewed; separate from service health |
| Clarification, skipped statements, provider errors | Per-statement execution outcomes; clarification/skipping can be correct |
| ERE completed/blocked/unsupported/unavailable/error | Relationship outcomes; blocked/unsupported can be correct |
| Request p50/p95/max | Client receipt timing, nearest-rank; small samples cannot establish an SLO |
| Jev/RAG/ERE stage timings | Only correlated log events with recorded timing fields |
| Reranker fallback counters | Delta of process-wide counters; concurrent traffic may contribute; resets are flagged |
| Retrieval recall@5/MRR@5/top-1 before/after | Only labeled query-hash events containing candidate order lists |

No retrieval quality result is fabricated from final verdicts, cosine distances,
reranker scores or operational success rates. Supply `--retrieval-gold labels.json`
only for explicitly annotated query labels, in the form
`{"<exact query_sha256>": ["UNRATE"]}`. Original/proposed orders come from real
`reranker_active` or `reranker_shadow` `compared` events. Without both labels and
events, retrieval quality is `unmeasured`. Shadow order is reported separately
because it is not the served order. Metrics count query events, so repeated
queries are repeated observations, not independent samples.
The current experiment freezes agent-authored labels before the live run; it does
not claim human review or an independent holdout. Human review is required before
using these labels as a production-quality benchmark.

## Existing instrumentation inspected

- `services/api/src/antagonist_api/logger.py`: correlation IDs, structured HTTP
  status/duration; raw input is replaced by hashes/lengths.
- `services/api/src/antagonist_api/extraction/jev_client.py`:
  `jev_stage_completed` and `jev_stage_failed`. Token counts are cumulative
  within the client; this prototype does not incorrectly sum them as per-call usage.
- `services/api/src/antagonist_api/retrieval.py`: `rag_search_failed` and
  DEBUG `rag_search_completed` with returned/accepted candidate counts.
- `services/rag_api/api.py`: `search_completed`, final candidate IDs/distances,
  retrieval and rerank time, query hash; `/ready` catalog/model identities.
- `services/rag_api/reranker.py`: original/proposed candidate orders and raw
  model scores for compared events; process counters for unavailable/busy/skipped
  outcomes, some of which return before a per-query comparison event is emitted.
- `services/api/src/antagonist_api/orchestration/argument_pipeline.py`:
  `argument_completed` contains analysis ID, counts and duration, not the complete
  stage response. Per-statement statuses in this prototype come from receipts.
- `services/api/src/antagonist_api/orchestration/ere_adapter.py` and
  `ere_client.py`: ERE request/relationship events; mapping refusals and failed
  factual gates do not necessarily emit an ERE service event.

## Proposed alerts and validation

Thresholds are **experiment proposals**, not agreed production thresholds:
any request/scoring/check/provider/ERE availability failure, empty run, identity change,
reranker fallback, or mean reciprocal-rank regression on labeled events; p95
above 30 seconds by default (`--p95-seconds` overrides). Unlabeled request mix
changes cannot be diagnosed as quality drift from these thresholds alone.
Unscored arithmetic and compared queries without labels produce explicit coverage
alerts; they do not claim a wrong answer or a retrieval failure.

Synthetic tests inject HTTP failure, stage mismatch, dependency failure, ERE
failure, latency violation, candidate rank degradation and counter resets. They
also verify that expected clarification/unsupported outcomes do not trigger
failure alerts and unrelated request logs cannot pollute this sample. These
tests demonstrate detector behavior, not observed production incidents.

## What promotion would require

1. Agree reviewed labels, denominators, minimum sample sizes and thresholds by
   claim category. Retain versioned reference expectations outside training.
2. Add approved, privacy-preserving per-statement outcome events and explicit
   query/stage/statement identifiers. Request-level correlation alone cannot
   reliably attach every rewritten retrieval query to a golden subclaim.
3. Schedule fixed-input evaluation and a human-reviewed production sample;
   compare model/catalog/prompt versions and input categories over time.
4. Publish aggregate metrics to the selected monitoring backend; configure and
   exercise alerts with a documented owner. No monitoring backend was selected
   or deployed by this experiment.
5. Keep ERE evaluation separate: report attachment reliability is measured here;
   held-out forecast quality, uncertainty and causal validity are not.

The current experiment supports review of these changes. It does not establish
production quality drift, calibrated confidence, generalization accuracy or an
ERE forecasting improvement.
