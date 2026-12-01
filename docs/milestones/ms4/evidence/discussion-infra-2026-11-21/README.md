# Discussion infrastructure: read-only configuration inspection

**Observed:** November 21, 2026, approximately 09:50–09:56 UTC.  
**Scope:** Read-only GCP control-plane queries and local Pulumi login check. No
service request, provider inference, cloud mutation, API enablement, Pulumi
preview/apply, stack initialization or deployment was performed for this record.  
**Checkout:** `feat/ms4-discussion-live`, HEAD
`b27cbb49a3b0cabb8be92c571f35996213f4e20e`, with uncommitted implementation and
pre-existing changes. That HEAD is not an identity for the complete working tree.

## Access and existing resources

`gcloud projects describe the-antagonist-513806 --format=value(projectId) --quiet`
completed with exit 0 and the expected project ID after the user's reauthentication.
Queries used explicit project/region, `--quiet`, subprocess timeouts and selected
nonsecret output. No access token or secret payload was printed or saved.

Cloud Run service listing/descriptions in `us-central1` returned:

| Service | Latest ready revision recorded by control plane | Configured image digest | Selected configuration |
|---|---|---|---|
| `antagonist-api` | `antagonist-api-00009-4l7` | `f91adcc17d274f3bfd2eda3c7db40ec1d68bd8b76ce44a3282dd1cc93113eeaf` | `AUTH_MODE=firebase`; RAG/ERE auth `google-id-token`; timeout 330 seconds; concurrency 80 |
| `antagonist-rag` | `antagonist-rag-00002-z5s` | `52032d2b926dd2a18e43fbc1a90bb1f34a7a4286bd38dba61f81c8e54fa93032` | `RERANKER_MODE=off`; timeout 120 seconds; concurrency 10 |
| `antagonist-ere` | `antagonist-ere-00001-62x` | `30ffb905640cd59f182ee4f063de03d4ec8d98c9fd5a3dec894dcf5ac85a4cf6` | timeout 30 seconds; concurrency 80 |

All use `us-central1-docker.pkg.dev/the-antagonist-513806/` repositories:
`antagonist/api`, `antagonist-data/rag` and `antagonist-ere/ere`, respectively.
The configured runtime identities are the corresponding
`antagonist-{api,rag,ere}-run@the-antagonist-513806.iam.gserviceaccount.com` accounts.
The control plane returned the existing `*-dha4u3j3ja-uc.a.run.app` URLs.
No Discussion worker appeared in this region's listing.

These are point-in-time resource/configuration observations. A stored ready
revision and URL do not establish current application health, Firebase login,
provider readiness, populated data, functional ERE or Discussion execution.
The observed cloud RAG configuration is off; no active learned-reranking claim
is supported by this inspection.

Firestore database listing failed with `SERVICE_DISABLED` for
`firestore.googleapis.com`. Cloud Tasks queue listing similarly failed for
`cloudtasks.googleapis.com`. Their resource inventories therefore remain
unverified; the empty stdout returned by the failed queue command is not proof
that no queues exist. No API was enabled.

Cloud Scheduler listing succeeded and returned `ere-pipeline-run` and
`reranker-vertex-ai-run`, both `PAUSED`, with schedule `0 6 1 * *`. Their configured
targets are Vertex pipeline-job creation URLs. No scheduler was invoked, paused
or resumed, and no pipeline execution was checked.

## Pulumi boundary and next preview

Checksum-verified Pulumi CLI `3.274.0` is installed locally outside the repository.
`pulumi whoami --verbose --non-interactive` exited 3 with:

```text
error: this command requires logging in; try running `pulumi login` first
```

This is a Pulumi backend access requirement, separate from working GCP CLI/ADC
credentials. No Pulumi state, actual API stack identity, organization membership
or secret-decryption capability was verified. No login was initiated.

The checked-in `services/api/pulumi/Pulumi.dev.yaml` references
`pamelafahimhlaing-gmail-com-org/antagonist-auth/dev`,
`pamelafahimhlaing-gmail-com-org/antagonist-rag/dev` and
`pamelafahimhlaing-gmail-com-org/antagonist-ere/dev`. A concrete preview needs
authorized access to the intended API stack and those outputs. Checked-in
encrypted values do not confer backend access or prove stack existence.

After appropriate backend access is available:

1. List accessible stacks and inspect the explicitly named existing API stack's
   configuration/state ownership without revealing secrets. Preserve its state;
   do not initialize a substitute or use `refresh` to resolve access errors.
2. Choose isolated staging ownership. A new stack needs its own project where
   feasible; in a shared project, distinct API service/repository names are needed
   in addition to Discussion names, and shared API/IAM ownership needs review.
3. Freeze tested source and image identities, prepare the explicit staging
   config, and keep Discussion, synthesis and dispatch off with Scheduler paused.
   Prefer an approved `imageDigest` for preview/promotion. The existing stack
   must not be renamed by applying the new-stack example as an overlay.
4. Run and retain an authenticated preview against that actual state. Review
   additions, replacements/deletions, imports, IAM, downstream references,
   protected persistence, model configuration and secrets before any apply.
5. Treat staging execution, Firebase/CORS, task OIDC/IAM, Firestore transactions,
   recovery/cancellation, real-provider reports and rollback as subsequent
   acceptance gates. Infrastructure mocks and this inspection do not close them.

See the [Discussion operations runbook](../../../../../infra/runbooks/discussion.md)
for implemented commands and the [integration plan](../../documents/DISCUSSION_LIVE_INTEGRATION_PLAN.md)
for the complete release/evaluation requirements.

## Subsequent offline coverage snapshot

**Pre-live-fix snapshot; superseded for release acceptance.** The first real
Docker/provider job later exposed a Vertex schema HTTP 400 and progressive UI
evidence handling defects. Runtime, contract and frontend fixes followed this
snapshot. The counts/manifests below remain the original passing evidence for
their exact candidate; they do not validate those later changes. A new final
coverage run is pending the next runtime freeze and provider checks.

After the control-plane inspection, fresh locked test images were built and
tested against the frozen production/test candidate captured at **10:00:06 UTC**.
This is separate offline evidence, not a cloud or model acceptance result.

| Lane | Result | Covered / executable serving lines | Line coverage |
|---|---|---|---|
| API, contracts, verification and Discussion | 3,950 passed | 2,248 / 2,545 API lines | 88.3301% |
| RAG | 87 passed, 2 skipped | 438 / 458 | 95.6332% |
| ERE report service/client | 90 passed | 172 / 185 | 92.9730% |
| Required backend union | All required lanes passed | **2,858 / 3,188** | **89.6487%; 50% gate passed** |
| Shared contracts/ML runtime, reported separately | Not used to rescue the backend floor | 1,950 / 2,441 | 79.8853% |

API includes all current Discussion API/jobs/pipeline integration tests and
`tests/unit/test_provider_deadlines.py`. The RAG skips are existing opt-in runtime
checks, not hidden failures. All three test containers used `--network none`,
with no provider credentials. Deprecation warnings were retained in logs.
No test or build failed in this snapshot. The serving denominator includes
unimported runtime files and uses executable-line union with matching source
hashes rather than averaging percentages. Shared code is separate.

The [candidate manifest](backend-coverage-20261121T100006Z/candidate-manifest.json)
records 240 scoped input-file hashes, the HEAD and working-tree SHA-256
`c6556bd91514c4eed2cea9af25ce3d5c8f1cabb24f9398a986661f949417c890`.
It is an explicitly scoped working-tree snapshot, not a committed release.
[Image identities](backend-coverage-20261121T100006Z/image-manifest.json),
[attempt receipts](backend-coverage-20261121T100006Z/attempt-receipts.json),
[coverage summary](backend-coverage-20261121T100006Z/summary.json) and
[post-run comparison](backend-coverage-20261121T100006Z/post-run-source-check.json)
are retained here. Only `jobs/README.md` changed after capture; no captured
executable/test source changed during the run. Later code changes require
appropriate revalidation and cannot inherit this receipt automatically.

The complete local, ignored output is under
`artifacts/discussion-coverage-final-20261121T100006Z/`, including build/test logs,
coverage JSON/XML/text, per-component manifests and combined output. Its
[artifact hashes](backend-coverage-20261121T100006Z/artifact-sha256.json) are
retained for verification. Earlier intermediate smoke reports remain under
`artifacts/discussion-coverage-smoke/`; their 68.6854% backend result preceded
the completed integration/transport tests and does not identify this candidate.

Reproduction used each service's Dockerfile with `--target tests`, then:

```text
docker run --rm --network none -e SOURCE_REVISION=<same-candidate-id> -v <output>:/app/artifacts/backend-coverage <locked-test-image> python scripts/run_backend_coverage.py <api|rag|ere>
python scripts/combine_backend_coverage.py <output> --floor 50
```

Separately, pinned Pulumi SDK typechecking plus three resource/configuration
tests, five coverage-combiner tests, Compose configuration parsing, Just parsing,
Hosting JavaScript syntax, new-document link checks and scoped whitespace checks
passed. These do not constitute a Pulumi preview or deployed IAM validation.

## Runtime artifact boundary and redacted trace follow-up

Later source inspection found that broad `COPY ml ml` instructions included
development expected-answer/example files in the API/ERE runtime build context.
Runtime Dockerfiles now copy project metadata and source explicitly; API tests
restore required `ml/data/evaluation` and `ml/data/examples` files only in the
test target. Contract schema exports are likewise copied into test targets.
RAG copies its Python modules instead of the entire component directory. The ML
runtime/training image uses the same explicit package boundary.

The exact evaluation API image
`sha256:0b5b907f7a95e68d1fd13dbec0f26ff061f2eea293f08dc38f78725b1bc091d0`
passed a read-only, network-disabled [first-party file audit](runtime-image-audit-api.json):
110 files, required API entrypoint present, zero prohibited paths. The audit
excludes third-party `.venv` content and does not claim that arbitrary future
data files are semantically safe. CI now audits API/RAG/ERE/ML runtime artifacts;
source import tests separately forbid tests, experiments, golden datasets and
retired pipelines. No model call is performed by either check.
Fresh narrowed runtime builds also passed at approximately 10:16 UTC:
[RAG](runtime-image-audit-rag.json) (16 first-party files),
[ERE](runtime-image-audit-ere.json) (51), and
[ML](runtime-image-audit-ml.json) (56), each with zero prohibited paths and
its expected entrypoint present. These receipts record exact image identities.

The [first failed provider job's metadata trace](redacted-traces/first-provider-job.json)
was produced from its saved public envelope using
`scripts/export_discussion_trace.py`. Source IDs are aliased; source text, authors,
quotes, URLs and generated prose are omitted. Known catalog series, valid dates,
statuses and role token counts remain; unknown model/code strings become
fingerprints. This is separate from the owner's full-text export, and remains
potentially identifying metadata. It establishes neither semantic acceptance
nor total provider cost.

Six adversarial exporter tests, two artifact-audit tests and the runtime import
boundary test passed together: **9 passed**. An earlier exporter-test attempt
reported five passes and two setup/teardown errors while pytest expanded the
one-megabyte oversized test value into its parameter identifier. Explicit short
test IDs resolved that harness problem; the subsequent six exporter cases passed.
No production behavior was changed by the exporter or audit utility.

The narrowed ML image packaging also passed its normal test target (**22 passed**)
and scientific ERE target (**43 passed**) with networking disabled. Logs are
[retained here](ml-packaging-tests.txt) and
[here](ml-ere-packaging-tests.txt). These use offline data and do not rerun the
live FRED acquisition pipeline.

The [10:23:37 UTC offline candidate](backend-coverage-20261121T102337Z/README.md)
retains the next coverage/image audit attempt. Its API test image accidentally
omitted contract examples, producing one empty-parameter skip; that test-only
directory was restored, and collection now fails if the corpus is missing.
`generation.py` also changed after that capture. The attempt remains evidence
for its recorded sources and is superseded for final release acceptance.

## Final frozen offline gate

**Subsequently superseded:** a narrow numeric-format guard fix and its regression
test followed this capture. These original passing counts remain dated
intermediate evidence; the next source snapshot requires its own receipt.

The [10:29:59 UTC final candidate](backend-coverage-20261121T102959Z/README.md)
passed **3,988 API tests**, **87 RAG tests** and **90 ERE tests**. API and ERE had
zero skips; the two RAG skips require externally mounted model/evaluation
artifacts. Required backend line coverage is **2,938 / 3,270 (89.8471%)**, above
the 50% floor; shared contracts/ML coverage remains separate at 80.0571%.

All 302 captured source/test/configuration inputs were unchanged at the post-run
check. Coverage source hashes and test-image harness files match that manifest.
The exact rebuilt evaluation API runtime image
`sha256:85dff915490aec80d76984afd8a0bfb88bbdfa69b04dccda9dd0a1e23a039790`
and the recorded RAG/ERE/ML runtime images passed the artifact audit; all audited
first-party files match the captured sources. Every test/audit container used
network isolation and no provider credentials. These are final offline receipts
for that frozen source, not model-semantic, cloud-preview or deployment approval.

## Final gate after the numeric-format fix

**Subsequently superseded for final source:** a source-authority safeguard and
regression tests followed the saved real-model review. The counts in this section
remain evidence for the 10:35:03 source; no later code inherits them automatically.

The [10:35:03 UTC final snapshot](backend-coverage-20261121T103503Z/README.md)
supersedes the preceding offline candidate. It passed **3,988 API**, **87 RAG**
and **90 ERE** tests; only the two explicit RAG artifact opt-ins were skipped.
Backend coverage is **2,937 / 3,269 (89.8440%)** and shared contracts/ML coverage
is **80.0571%**. All 302 captured files remained unchanged after the tests/audits.

The exact build06 evaluation API image
`sha256:e42e099607c7ebb7f58501d76ab03f7cc1af8d77668199b2f4ed5419adb92b2a`
matches every audited first-party file in this final snapshot. API/RAG/ERE/ML
artifact audits all passed. The source, harness, image and full-log hash receipts
are linked from that snapshot. These offline results do not close the separate
provider-semantic or cloud-deployment acceptance gates.

## Final source after the authority safeguard

The [10:42:55 UTC snapshot](backend-coverage-20261121T104255Z/README.md) is the final
offline receipt after the source-authority safeguard: **3,990 API**, **87 RAG**
and **90 ERE** tests passed, with two documented RAG artifact opt-ins skipped.
Backend line coverage is **2,945 / 3,274 (89.9511%)**; shared contracts/ML coverage
is **80.0571%**. All 302 captured inputs, measured sources and test-image harness
files match. No captured-file drift was found after the run.

The final build07 image
`sha256:99d5b102e245996eecffff171e6124cfb8280544b78971c801ed16d0865ec728`
matches the final source, and all four runtime artifact audits passed. Only
network-disabled inspection processes ran against this image; no new API server,
worker or paid model invocation validated the guard. The four saved live traces
remain historical evidence for their preceding images. **Semantic release
acceptance remains open**, as do cloud preview/deployment and hosted acceptance.
