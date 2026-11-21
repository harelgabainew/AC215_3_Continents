# Intermediate v5 backend coverage and runtime correspondence

Captured November 21, 2026 at 12:07:55 UTC for the frozen prompt-v5 candidate.
All offline gates below passed. Subsequent real-provider v5 validation found a
rounded-number guard rejection and a truncated 4,096-token role; v6 changes were
then requested. **This is intermediate evidence, not final v6 coverage or report
acceptance.** Earlier snapshots and the root's 4,004-test intermediate API run
remain unchanged.

Candidate identity, from the [279-file source manifest](candidate-manifest.json):

```text
b27cbb49a3b0cabb8be92c571f35996213f4e20e:working-tree:ab8348ee249133682e9554cf1a843f969746acf1e38d3faa8e3a37ebc80d777a
```

The scoped manifest includes non-documentation runtime code, tests and their
fixtures, contracts/examples/schemas, configuration, scripts, Dockerfiles and
component locks. Markdown, caches, installed dependencies, generated vector
stores and Pulumi dependencies are excluded while evidence documentation is
being updated. This is a scoped working-tree identity, not a claim that HEAD
alone represents the uncommitted build.

Before capture, the API Dockerfile's default test command was extended to include
`test_discussion_validation_continuation.py`. This changed only the test-stage
command; no application Python or runtime stage changed. The coverage runner
also discovers every `test_discussion_*.py` integration test.

| Locked test lane | Result | Serving executable lines covered |
|---|---:|---:|
| API | 4,025 passed; no skips | 2,442 / 2,746 (88.93%) |
| RAG | 87 passed; 2 existing model-artifact opt-in skips | 438 / 458 (95.63%) |
| ERE | 90 passed; no skips | 172 / 185 (92.97%) |
| **Backend union** | **4,202 passed; 2 skips** | **3,052 / 3,389 (90.06%)** |
| Shared contracts/ML union, separate | Included by API/ERE lanes | 1,963 / 2,452 (80.06%) |
| Extended runtime union | Backend plus shared | 5,015 / 5,841 (85.86%) |

The required backend executable-line floor is 50%; all serving files, including
unimported files, contribute to that denominator. Branch coverage is also
collected but is not the percentage in this table. The two RAG skips require an
explicit real artifact/external evaluation input. The separately prepared
model-bearing image has its own successful real-model checks; those checks are
not added to these coverage counts.

All test and audit containers used `--network none`, with no provider credentials
mounted. [Attempt receipts](attempt-receipts.json) record the exact build/test
commands and exit codes. Build and test logs are retained here. Existing
dependency deprecation warnings remain in the logs.

All three component receipts carry the same explicit candidate revision.
[Measured-source correspondence](coverage-source-correspondence.json) matches
every measured file against the frozen manifest. The
[test-image correspondence](test-harness-correspondence.json) compares 256 API,
106 RAG and 208 ERE source/fixture/harness files, with no differences, missing
files or unexpected first-party files. The
[post-run check](post-run-source-check.json) found no drift at the end of this
run. Later v6 edits are outside this snapshot.

The [runtime-image correspondence](runtime-source-correspondence.json) matched:

| Runtime | Exact local image ID | Compared application/config/lock files |
|---|---|---:|
| API v5 | `sha256:284eb2e1062b6ac726f67c8acbd8548be866e47a78acf2895f782a529f918f39` | 111 |
| Model-bearing RAG | `sha256:c6b9d606e4f084fa2bb635751f091408ecb5c917209a90744c5b5d86dfc5200f` | 16 |
| ERE | `sha256:6f841f1a6bf0a63f0eca552d82a4c243e417369b98354cb6bcdcdc289724aa49` | 51 |
| ML | `sha256:33137db88309554ddfe5405143348f9bb7e9eb19650634cbde5269b7a843bfb4` | 56 |

All four runtime artifact audits passed; they check first-party files for
accidental evaluation/test/golden data and credential paths, excluding installed
third-party dependencies. RAG model/cache content is covered separately by its
artifact manifest and model-bearing image receipt. No API/UI image was published
or deployed by this coverage run.

Full `.coverage`, JSON and XML reports remain in
`artifacts/discussion-coverage-final-20261121T120755Z/`; that historical directory
name does not imply final acceptance. [Artifact hashes](artifact-sha256.json)
identify those complete local outputs. Compact component manifests/text reports
and the [combined summary](summary.json) are retained here. Cloud preview/apply,
Firebase/Firestore/Tasks acceptance and semantic report acceptance are separate
release gates and are not established by these tests.
