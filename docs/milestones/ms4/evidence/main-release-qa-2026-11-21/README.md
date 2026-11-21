# Main publication QA — November 21, 2026

The user authorized QA, documentation, deployment and publication to GitHub main.
The remote main tip matched the development base b27cbb4 at the initial fresh fetch.
This record describes local release checks; Git history and GitHub Actions provide
publication and remote-check identities. It is not a cloud deployment receipt.

## Fresh checks

- API: 4,031 passed, freshly built current test image and coverage selection.
  Earlier runs against a stale local image alias are not the candidate result.
- RAG: 87 passed, 2 documented opt-in skips; ERE service: 90 passed.
- Scientific ERE pilot: 43 passed; ML export: 22 passed.
- Frontend: contracts, formatting, lint, types, 124 unit tests and build passed.
- Browser: 29 passed, one passed on retry, four opt-in skips. The mobile refresh
  case was then repeated three times with retries disabled: all three passed.
  The initial timing failure is retained in browser.txt, not hidden.
- Actual isolated Nginx/API fixture integration: seven passed.
- Pulumi mocks/type checks: four API and four RAG tests passed.
- Dependency audit: no unexcepted high/critical; five low/moderate advisories remain.
- Data integrity: 10 tests passed. Inventory now includes 6,362 data/evidence files;
  6,188 additions, zero changed existing entries and zero removals. This adds the
  preserved MS4 development evidence and fixtures, not new training labels.

Logs in this directory retain exact results. The earlier frozen source/image
coverage record remains the 90.0468% backend measurement; these checks do not
relabel local model evidence as independent held-out accuracy.

## Publication scope and limits

Runtime, contracts, UI, Docker, infra definitions, tests, plans and historical
research/evaluation evidence are included. Local job/budget SQLite databases,
workspace backup patch/inventory files and one empty historical budget.json are
excluded by explicit ignore rules. These originals remain on disk. Links to
those items in older evidence refer to local-only artifacts, not GitHub downloads.
The empty failed capture initially broke JSON inventory parsing; excluding that
invalid local capture preserves it without presenting it as valid JSON evidence.
No credentials, ADC files or model weights are intended for publication.

All three roles remain explicit opt-ins. The normal local preview uses the tested
Vertex Gemini 3.8 Flash configuration; its bounded quality review and residual
relationship/stance wording issues are documented in the release-followup record.

## Cloud deployment is blocked

Pulumi whoami still reports that login is required. The current Google identity
is connected to the existing project, but does not grant team Pulumi state access
or the required new database/IAM permissions. No stack apply or Firebase release
was attempted without those prerequisites. Immutable API/web/reranker artifacts
are already published. Use infra/runbooks/discussion-cloud-handoff.md with an
existing authorized teammate. Pushing main triggers tests, not automatic deployment.

Publication audit: 7,107 staged files were scanned for the four configured secret
values (including decompressed contents of the source ZIP); no matches found.
This is a scoped byte scan, not universal secret detection. Maintained code's
whitespace check passed. Historical Markdown hard breaks and raw log whitespace
are preserved, so the unrestricted all-artifact whitespace check reports them.

## CI security correction

The first published commit 7d293fb passed every GitHub Tests job except
frontend-security. Its fresh vulnerability database identified vulnerable Nginx
1.30.6-r1 and libxml2 2.13.9-r2 in the pinned runtime base. The base's latest stable
tag still resolved to the same digest. APK repository metadata supplied patched
nginx 1.30.7-r0 and libxml2 2.13.9-r3, but the vendor's unused geoip/image-filter/njs/
xslt modules pinned the old nginx version. None is loaded or used by this app.
The Dockerfile removes those four unused modules and explicitly installs the
patched packages while preserving the unprivileged configuration and user.

The rebuilt web image is sha256:206e190c4f07fa834dfd229d20c3478ffb721956939562a94227f78c569afc23.
The same pinned Trivy scanner reports zero HIGH/CRITICAL findings in fixed-container-scan.json.
The original scan is retained in initial-container-scan.json. Older web image and
source-handoff archive receipts remain historical; use the corrected main Dockerfile
and new image for subsequent deployment. API/worker/model artifacts are unchanged.
The corrected image passed all seven isolated real HTTP integration cases and
was published under its immutable digest in the existing project registry.
No Cloud Run or Firebase release was performed. The local web container was
upgraded separately; API/worker configuration and existing jobs are preserved.
