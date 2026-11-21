# Frozen v6 offline coverage and runtime correspondence

Captured November 21, 2026 at 12:24 UTC after the prompt-v6 runtime freeze and
the local Discussion/ERE startup correction. All offline gates below passed.
This receipt establishes the recorded source/test/image relationship; real
provider semantic acceptance and deployment into the team cloud remain separate
gates. The earlier v5 and 4,004-test API measurements remain intermediate evidence.

Candidate identity from the [286-file manifest](candidate-manifest.json):

```text
b27cbb49a3b0cabb8be92c571f35996213f4e20e:working-tree:bb712cc7305657592f5eea930f211099cd22029cf6823ddd593a06df6140e947
```

The scope includes runtime code, tests and fixtures (including the observed v5
rounding regression), contracts/examples/schemas, configuration, scripts,
Dockerfiles and component locks. It also includes standard Compose, Discussion
and Vertex overlays, `justfile`, the non-secret env sample and CI configuration.
Markdown, caches, installed dependencies and generated vector stores are excluded
while documentation is updated. HEAD alone does not identify this dirty build.

Both Discussion startup recipes now include ERE. API and worker default to the
same internal ERE URL; an explicit empty `DISCUSSION_ERE_API_URL` remains possible.
The default Docker API test command includes the continuation integration test.
The evaluated v6 profile explicitly uses 8,192 output tokens; the existing
4,096-token defaults and aggregate application budgets were not changed.

| Locked test lane | Result | Serving executable lines covered |
|---|---:|---:|
| API | 4,031 passed; no skips | 2,466 / 2,773 (88.93%) |
| RAG | 87 passed; 2 existing model-artifact opt-in skips | 438 / 458 (95.63%) |
| ERE | 90 passed; no skips | 172 / 185 (92.97%) |
| **Backend union** | **4,208 passed; 2 skips** | **3,076 / 3,416 (90.05%)** |
| Shared contracts/ML union, separate | Included by API/ERE lanes | 1,963 / 2,452 (80.06%) |
| Extended runtime union | Backend plus shared | 5,039 / 5,868 (85.87%) |

The backend executable-line floor is 50%; all serving files, including unimported
files, contribute. Branch coverage is also collected but is not the percentage
in this table. RAG's two opt-in skips need explicit model/external evaluation
inputs. The model-bearing RAG image has separate successful actual-model parity
and serving-image checks; those are not added to these coverage counts.

All test and audit containers used `--network none` without provider credentials.
[Attempt receipts](attempt-receipts.json) record commands and exit codes; build
and test logs are retained here, including dependency deprecation warnings.
Every component manifest carries the same explicit candidate revision.

[Measured-source correspondence](coverage-source-correspondence.json) matches all
measured files to the frozen manifest. The [test-image comparison](test-harness-correspondence.json)
matches 257 API, 107 RAG and 209 ERE source/fixture/harness files, with no missing,
different or unexpected first-party files. The [post-run check](post-run-source-check.json)
found no drift at capture. A later source change would require a new matching
receipt rather than reusing these percentages.

The [runtime correspondence](runtime-source-correspondence.json) matched:

| Runtime | Exact local image ID | Compared application/config/lock files |
|---|---|---:|
| API v6 | `sha256:edfc443cb3c1c3acaafbf87f10df97b196721b8763ff892136b38716ef42e156` | 111 |
| Model-bearing RAG | `sha256:c6b9d606e4f084fa2bb635751f091408ecb5c917209a90744c5b5d86dfc5200f` | 16 |
| ERE | `sha256:6f841f1a6bf0a63f0eca552d82a4c243e417369b98354cb6bcdcdc289724aa49` | 51 |
| ML | `sha256:33137db88309554ddfe5405143348f9bb7e9eb19650634cbde5269b7a843bfb4` | 56 |

All four runtime artifact audits passed. They inspect first-party files for
accidental evaluation/test/golden inputs and credential paths, excluding installed
third-party dependency trees. RAG model/cache content is covered by its separate
approved artifact manifest and publication receipt. Coverage and file audits do
not certify report semantics or cloud IAM behavior.

Full `.coverage`, JSON and XML reports remain in
`artifacts/discussion-coverage-final-20261121T122400Z/`.
[Artifact hashes](artifact-sha256.json) identify those full local outputs.
Compact component manifests/text reports, logs and the [combined summary](summary.json)
are retained here. Publication and any final live acceptance are recorded by
separate release-followup receipts; no stack apply was performed by this run.
