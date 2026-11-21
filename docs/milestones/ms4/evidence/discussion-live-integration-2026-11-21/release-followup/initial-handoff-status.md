# Initial local handoff status (historical)

Captured before the November 21 release-follow-up table update. These earlier
measurements and blockers are preserved; see README.md for the current state.

| ID | Work package | Depends on | Exit evidence | Status, November 21 |
|---|---|---|---|---|
| I0 | Capture working-tree baseline, relevant tests and preserved experiment findings. | Saved plan | Reproducible baseline and explicit scope/diff record. | Captured source/status/patch baseline; restored-environment baseline 198 tests passed. |
| I1 | Temporal context and source/identity/status contracts. | I0 | Schema/guard checks and date regressions. | Implemented and tested offline; extraction now uses the job reference date. |
| I2 | Production classification/verification/record assembly with budgets. | I1 | Ownership, arithmetic, partial failures and Single claim parity. | Implemented and tested offline; 12 real-provider development jobs retain all 54 sources, including partial results. No production experiment/golden imports. |
| I3 | Job routes, repositories, dispatch, worker, authorization and recovery. | I1/I2 | Lifecycle, isolation, idempotency, restart and cancellation. | Implemented; SQLite/controlled cloud-adapter tests pass. Hosted IAM/storage execution remains unverified. |
| I4 | Hosted generation and full-report evaluation. | I1/I2 | Structure plus independent semantics, latency/cost. | Vertex adapter and development runs complete; US$0.454416 accounted against US$5. Four selected latest cases structurally complete all roles, but source-authority defects block semantic acceptance. Final guard rejects the two affected outputs in offline replay; no later paid full-job run. |
| I5 | Separate Live input/workspace and job API. | I1/I3/I4 | Browser/refresh/partial/citations/Demo isolation. | Implemented; 123 unit tests, 28 Linux browser cases plus 4 explicit opt-in skips, 7 real HTTP fixture cases and 8 final focused desktop/mobile checks passed. Real-provider browser attempts and read-only final screenshots saved; Demo preserved. |
| I6 | Compose, CI and coverage. | I2-I5 | Fresh images, controlled tests, measured coverage and full local path. | Final source: API 3,990, RAG 87 (+2 opt-in skips), ERE 90 passed; backend 2,945/3,274 = 89.9511%. Build07 runtime/source and all four image data-boundary audits passed. Paid full-job evidence predates final authority guard. |
| I7 | Pulumi resources, IAM and staging. | I3/I6 | Preview and private authenticated execution. | Code and SDK/mock checks pass; GCP read access restored. Pulumi login required before state/preview; no deployment. |
| I8 | Hosted end-to-end, failure/recovery and rollback acceptance. | I4/I7 | Same-job trace/UI and recovery receipts. | Not executed; depends on staging and independent semantic gates. |
| I9 | Bounded allowlist release and handoff. | Local/cloud gates | Recorded flags/versions/status/limits. | Local handoff, evidence/review reports and runbook complete. Isolated paid stack stopped; zero active jobs. Production Live/synthesis remain off; not released, committed or pushed. |

The [final offline receipt](../../discussion-infra-2026-11-21/backend-coverage-20261121T104255Z/README.md), [all-attempt summary](../validation-summary.json), [semantic review](../SEMANTIC_REVIEW.md) and [final guard replay](../offline-authority-guard-replay/README.md) distinguish final-source tests from earlier live runs. Mock-backed checks are not live-provider acceptance. Generation remains disabled by default pending I4; only explicitly bounded development validation enabled it. Local implementation, independent acceptance and hosted release are separately reported.

