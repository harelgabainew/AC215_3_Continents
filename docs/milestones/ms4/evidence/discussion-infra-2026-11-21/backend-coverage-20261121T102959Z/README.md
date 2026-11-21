# Final offline candidate: November 21, 10:29:59 UTC

**Subsequent status: intermediate, superseded for release acceptance.** A later
real provider attempt exposed a narrow numeric-format false rejection for the
unsigned magnitude of an existing same-series calculated change. The generation
guard and its regression test changed after this snapshot. All original counts,
hashes and image identities below remain evidence for the captured source only.

This is the final offline gate for the frozen source captured in the [candidate manifest](candidate-manifest.json), not provider-semantic or deployed-cloud acceptance. The restored contract-example corpus is included; API has no skipped tests.

| Lane | Test result | Covered / executable serving lines | Line coverage |
|---|---|---|---|
| API, contracts, verification and Discussion | 3,988 passed | 2,328 / 2,627 | 88.6182% |
| RAG | 87 passed, 2 opt-in skips | 438 / 458 | 95.6332% |
| ERE | 90 passed | 172 / 185 | 92.9730% |
| Required backend union | All required lanes passed | **2,938 / 3,270** | **89.8471%; 50% gate passed** |
| Shared contracts/ML runtime, separate | Not included in backend floor | 1,963 / 2,452 | 80.0571% |

The two RAG skips require a mounted exported checkpoint and frozen candidate documents. All test and audit containers had networking disabled and no provider credentials. The [attempt receipts](attempt-receipts.json) record zero build/test/combiner failures. Deprecation warnings and a transient Docker Desktop pipe-preface warning are retained in full logs; the API build completed successfully.

The 302-file manifest includes serving sources, locks, configuration, all tests, contract schemas/examples, golden evaluation inputs and evaluation scripts. It describes an explicitly scoped working tree, not a commit or whole-repository identity. Every measured coverage source matches it. The [test-harness comparison](test-harness-correspondence.json) also matched 165 API, 97 RAG and 106 ERE harness files inside the exact test images. The [post-run check](post-run-source-check.json) found no changed or missing captured files. Coverage includes unimported serving modules and unions executable lines with matching hashes rather than averaging percentages.

The exact final evaluation API runtime image is `sha256:85dff915490aec80d76984afd8a0bfb88bbdfa69b04dccda9dd0a1e23a039790`. All 110 first-party API files matched the captured source/metadata/configuration. The [runtime comparison](runtime-source-correspondence.json) likewise matched every audited first-party file in RAG (16), ERE (51) and ML (56). All four artifact audits found zero prohibited paths and the expected entrypoint. Third-party `.venv` content is outside that audit; file checks do not certify arbitrary future data content or deployed IAM.

[Coverage summary](summary.json), [test image identities](image-manifest.json), per-component manifests/text reports, source comparisons and runtime-audit receipts are retained here. Full JSON/XML reports, build/test logs and coverage databases remain in `artifacts/discussion-coverage-final-20261121T102959Z/`; their [hashes](artifact-sha256.json) are preserved. Earlier attempts remain immutable historical evidence and do not replace this snapshot.
