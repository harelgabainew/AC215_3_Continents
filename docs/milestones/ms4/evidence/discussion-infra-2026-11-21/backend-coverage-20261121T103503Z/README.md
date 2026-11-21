# Final offline candidate: November 21, 10:35:03 UTC

**Subsequent status: intermediate, superseded for the final source.** A later
source-authority safeguard and two regression cases were added after reviewing
the saved real-model prose. That safeguard is offline-validated only; the live
jobs were not rewritten or rerun. The original counts and hashes below remain
evidence for this snapshot.

This final offline gate follows the narrow numeric-format guard fix. The only captured changes from the preceding 10:29:59 snapshot were `discussion/generation.py` and its domain test. Provider-semantic and deployed-cloud acceptance remain separate gates.

| Lane | Test result | Covered / executable serving lines | Line coverage |
|---|---|---|---|
| API, contracts, verification and Discussion | 3,988 passed; no skips | 2,327 / 2,626 | 88.6139% |
| RAG | 87 passed, 2 opt-in skips | 438 / 458 | 95.6332% |
| ERE | 90 passed; no skips | 172 / 185 | 92.9730% |
| Required backend union | All required lanes passed | **2,937 / 3,269** | **89.8440%; 50% gate passed** |
| Shared contracts/ML runtime, separate | Not included in backend floor | 1,963 / 2,452 | 80.0571% |

The RAG skips require a mounted real exported checkpoint and frozen candidate documents. Every test and audit container had networking disabled and no provider credentials. All three fresh builds/tests and the combiner exited zero; deprecation warnings remain in logs. The gate includes unimported serving modules and unions executable lines with matching source hashes rather than averaging percentages.

The [candidate manifest](candidate-manifest.json) identifies 302 scoped source, lock, configuration, test, contract-example/schema and evaluation-harness files. This is a working-tree identity, not a commit or whole-repository identity. [Every measured source matched](coverage-source-correspondence.json); [test-image harness correspondence](test-harness-correspondence.json) also matched 165 API, 97 RAG and 106 ERE files. The [post-run comparison](post-run-source-check.json) found no captured-file drift.

The exact build06 evaluation API runtime image is `sha256:e42e099607c7ebb7f58501d76ab03f7cc1af8d77668199b2f4ed5419adb92b2a`. [Runtime correspondence](runtime-source-correspondence.json) matched all audited first-party files: API 110, RAG 16, ERE 51, ML 56. All four runtime artifact audits found zero prohibited paths and the expected entrypoint. Third-party `.venv` files are outside this check; it does not certify future data semantics, model output or deployed IAM.

[Coverage summary](summary.json), [test image identities](image-manifest.json), [attempt receipts](attempt-receipts.json), per-component text reports/manifests and source/image comparisons are retained here. Complete JSON/XML coverage reports, databases and build/test logs remain in `artifacts/discussion-coverage-final-20261121T103503Z/`; their [hashes](artifact-sha256.json) are preserved. The earlier 10:29:59 and 10:23:37 snapshots remain dated intermediate evidence.
