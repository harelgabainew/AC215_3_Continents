# Offline candidate at 10:23:37 UTC

This intermediate candidate is preserved, not final release acceptance. API tests passed 3,981 with one skipped contract-example parametrization because the new test target omitted `packages/contracts/examples`. That directory is now restored only in the test target; a subsequent run must validate it. RAG passed 87 with its two explicit model-artifact opt-in skips; ERE passed 90. All containers had network disabled and no provider credentials. The backend line-union gate passed at 2,913 / 3,247 (89.7136%); shared contracts/ML code is separate (1,963 / 2,452, 80.0571%).

The source manifest records 251 scoped files and the working-tree identity. `generation.py` changed after capture; later source cannot inherit these results. Four immutable runtime images passed the first-party artifact audit and matched the captured runtime-source subsets. The API image was `sha256:181845b621f2aa4f3777dc57cd23f3a41202b8f28cd3b6f1b308aaa43ba7fdc1`. These receipts establish file/source correspondence, not semantic or deployed-cloud acceptance.

Full test/build logs and coverage reports remain in `artifacts/discussion-coverage-candidate-20261121T102337Z/`. Compact manifests, summary, skip reason and hashes are retained here. Docker emitted a transient pipe-preface warning during the successful RAG build; all three build/test exit codes were zero.
