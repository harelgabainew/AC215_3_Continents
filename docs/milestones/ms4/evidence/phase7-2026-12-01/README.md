# Phase 7 evidence — December 1, 2026

See [the report](../../documents/PHASE7_LATENCY_REPORT.md) for scope, results and limitations.

- `recorded-before-valid/summary.json` and `recorded-after/summary.json`: identical
  recorded outcomes through actual API/storage/stage publication. They measure
  local worker overhead, not provider quality or cloud/browser latency.
- `live-before/` and `live-after/`: real provider calls, complete public Claim and
  Discussion responses, stage timings and usage. Both Discussion outcomes are
  partial due to the existing per-job input-token allowance; both Claim
  assessments complete. Keep failures in the comparison.
- `comparison.json`: per-provider elapsed totals and cumulative operator usage.
- `factual-comparison.json`: explicit comparison of numerical evidence and source
  classifications across the two live runs.
- `local-runtime.json`: matching API/worker runtime hashes, HTTP health and
  unchanged saved-session count after startup.

Reproduce the offline comparison inside the locked API test image with network
disabled using `scripts/benchmark_phase7_workers.py --variant before|after
--output <new-directory>`. Run each variant in a fresh process. The driver
reproduces the baseline polling policy and exercises actual routes, repositories
and workers; dedicated regression tests exercise the actual polling-loop entrypoints.
The full API lane is `python scripts/test_lanes.py run api` in that image.

The [declared live batch](../../documents/PHASE7_LIVE_VALIDATION_BATCH.md) is finished;
do not silently rerun it. Private environment files, the original dollar ledger,
SQLite session backups and raw console logs remain in ignored local locations.
The selected JSON evidence contains no credentials. No cloud execution or
independent semantic acceptance is implied.
