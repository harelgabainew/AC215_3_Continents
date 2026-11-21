# Frozen API v6 and web v3 handoff artifacts

**Superseded web runtime:** The later [publication QA](../../../main-release-qa-2026-11-21/README.md)
replaces the web image with the patched `206e190c…` digest. Use current main and the
[operator handoff](../../../../../../../infra/runbooks/discussion-cloud-handoff.md); the earlier source archive below is historical. API/model artifacts are unchanged.

The changes are uncommitted and unpushed. The recorded Git HEAD alone does not
contain this integration. The source-only owner archive and per-file manifest
are identified by [the packaging receipt](owner-handoff-package.json). Transfer
that archive/checksum explicitly; do not tell an operator to pull unpublished
changes. It includes the updated Pulumi programs/locks, audited runtime sources,
frontend build inputs and static bundle, with existing stack configs/state and
private runtime/evaluation data excluded. Its `HANDOFF.md` gives overlay and
verification instructions for the recorded base commit.

On November 21, 2026, the exact audited API v6 image and tested web v3 image were
published under unique content-addressed tags in the **existing** shared project's
Artifact Registry. [Registry publication](registry-publication.json) confirms
the remote digests. No `latest` tag, Cloud Run service, Firebase release or Pulumi
state was changed. No generation calls were made by artifact preparation.

| Artifact | Immutable identity |
|---|---|
| API and worker image | `us-central1-docker.pkg.dev/the-antagonist-513806/antagonist/api@sha256:edfc443cb3c1c3acaafbf87f10df97b196721b8763ff892136b38716ef42e156` |
| Web runtime image | `us-central1-docker.pkg.dev/the-antagonist-513806/antagonist/web@sha256:390a6ad5410b0c122690b21b53f10fb536b644be663741d559b3a29b3b10f932` |
| Backend source/test/config manifest | `bb712cc7305657592f5eea930f211099cd22029cf6823ddd593a06df6140e947` |
| Frontend build-input manifest | `1aeaf984784febeb99e4641176791c7f195de870143ada0da9306981969da520` |
| Static frontend archive SHA-256 | `7a8994da3306567ec9cc341f72caab78d08d761c243abaccbe4179c7620c6a1b` |

The [frozen v6 backend receipt](../../../discussion-infra-2026-11-21/backend-coverage-20261121T122400Z/README.md)
records 4,031 API, 87 RAG and 90 ERE passing tests, two documented RAG opt-in skips,
90.05% backend executable-line coverage, matching source/harness files and clean
runtime artifact audits. The API and worker use the same image with different
entrypoints. Actual cloud auth, durable execution and semantic acceptance remain
separate release gates.

The [frontend source manifest](web-source-manifest.json) covers 146 inputs. A
source-matched build target was materialized using the pinned Dockerfile and its
`npm run check` gate; the [build log](web-build-source-check.log) preserves cache
reuse and the exact build. All 145 copied inputs matched the build image (the
additional `.dockerignore` is a context-control input, not copied into the image).
All 28 compiled static files byte-match the already-tested `ui-v3` runtime image.
This correspondence check does not claim that browser tests were rerun here;
the UI/browser acceptance receipts belong to the frontend release-followup work.

The [static-bundle receipt](frontend-static-bundle.json) records each file hash,
the build/runtime image identities and archive checksum. The archive is local:

```text
artifacts/discussion-release-handoff-v6/frontend-dist-7a8994da3306567ec9cc341f72caab78d08d761c243abaccbe4179c7620c6a1b.tar.gz
```

It is 358,583 bytes, deterministically packed from `dist/client`, and excludes
Nginx's unrelated base-image `50x.html`. The archive contains no source/test/eval
directories, secret env files, ADC files or source maps; no common OAuth/JWT or
private-key token patterns were found. Real secret env inputs were excluded from
the Docker context. This is a bounded artifact scan, not a general secret-detection
guarantee. Tokens used to publish images were passed only by stdin to a temporary
Docker credential directory outside the repository, then removed.

The archive does not bake `/app-config.json`. The existing Firebase Pulumi stack
builds the frontend, adds public runtime configuration from the existing auth/API
stack outputs, and owns the Hosting release. The archive is a source-matched
handoff/reference artifact; do not bypass the stack by invoking the deployment
helper independently. The Docker web image is for the local/proxy runtime, while
Firebase serves the static files. No new site or auth owner is required.

Use the [existing-team operator handoff](../../../../../../../infra/runbooks/discussion-cloud-handoff.md)
for stack access, exact configuration, preview guards and rollback. In particular,
the existing API `api-image` resource retention transition must be reviewed with
the actual team state before applying the image override. Registry availability
does not remove that access blocker or establish a deployed Discussion workflow.
