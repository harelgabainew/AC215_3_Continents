# Final offline candidate: November 21, 10:42:55 UTC

This is the final source after the observed source-authority wording regression was guarded. Only `discussion/generation.py` and its domain tests changed from the 10:35:03 candidate. **The new guard has offline validation only. No post-change paid provider run or worker execution was performed; semantic release acceptance remains open.** Saved live jobs and their metadata traces remain evidence for their earlier images, not build07.

| Lane | Test result | Covered / executable serving lines | Line coverage |
|---|---|---|---|
| API, contracts, verification and Discussion | 3,990 passed; no skips | 2,335 / 2,631 | 88.7495% |
| RAG | 87 passed, 2 opt-in skips | 438 / 458 | 95.6332% |
| ERE | 90 passed; no skips | 172 / 185 | 92.9730% |
| Required backend union | All required lanes passed | **2,945 / 3,274** | **89.9511%; 50% gate passed** |
| Shared contracts/ML runtime, separate | Not included in backend floor | 1,963 / 2,452 | 80.0571% |

The two RAG skips require a mounted exported checkpoint and frozen candidate documents. Every test/audit container used network isolation and no provider credentials. All three fresh builds/tests and the combiner exited zero. Test deprecations and a transient Docker Desktop pipe-preface message during the successful RAG build remain in full logs. The required gate includes unimported serving files and unions executable lines with matching source hashes rather than averaging percentages.

The [candidate manifest](candidate-manifest.json) captures 302 scoped source, lock, configuration, test, schema/example and evaluation-harness files. It identifies an uncommitted working tree, not a commit or whole-repository snapshot. [Measured source hashes](coverage-source-correspondence.json), [test harness files](test-harness-correspondence.json) and the [post-run source check](post-run-source-check.json) all match, with no captured-file drift.

The exact build07 API runtime image is `sha256:99d5b102e245996eecffff171e6124cfb8280544b78971c801ed16d0865ec728`, tagged `antagonist-discussion-eval-api-final`. The audit invoked only a network-disabled file-inspection process, not an API server or worker. [Runtime correspondence](runtime-source-correspondence.json) matched all first-party files: API 110, RAG 16, ERE 51, ML 56. Each artifact audit found zero prohibited paths and its expected entrypoint. Third-party `.venv` content is excluded; these checks do not certify model output, future data semantics or deployed IAM.

[Summary](summary.json), [test image identities](image-manifest.json), [attempt receipts](attempt-receipts.json), per-component text reports/manifests and source/image comparisons are retained here. Full JSON/XML reports, coverage databases and build/test logs remain in `artifacts/discussion-coverage-final-20261121T104255Z/`, with their [hashes preserved](artifact-sha256.json). Earlier snapshots remain dated intermediate evidence. Cloud preview/deployment and independent semantic acceptance have not been established by this offline run.
