# Phase 5 branch readiness - December 1, 2026

## Publication status and scope

Prepared for Harel's review on `feat/ms4-frontend-cleanup`, based on `afbe12b`.
A fresh fetch found local HEAD and the remote branch equal (0 ahead / 0 behind).
No commit, push, PR, hosted CI run, cloud preview or deployment was performed.
This is readiness for a branch push, not production or semantic acceptance.

The candidate includes the uncommitted Phase 3/4 evidence-first navigation and
recovery repairs, local daily-budget override, Phase 5 agents/coverage/Claim
assessment, and the selected Option A design and cited-headline contracts.
Earlier grounding, deterministic checking and ERE functionality remain in place.
See [Option A results and limits](PHASE5_OPTION_A_IMPLEMENTATION.md).

[Publication file list](../PHASE5_PUBLICATION_FILES.txt) is the explicit proposed
commit scope. It excludes 1,433 untracked historical experiment/audit files,
including four experiment directories and `audit/evidence/`. Those files remain
untouched locally; do not use `git add .` for this publication. The old audit's
UTF-16 `github-checks.jsonl` makes an unrestricted working-tree data check fail;
it is outside this candidate. The selected candidate was checked separately in
an isolated temporary checkout. No history, evidence or labels were deleted.

## Corrections from this readiness review

- Registered 23 new Phase 5 evidence JSON files in `data/manifest.json`; no existing
  registered data or hashes changed. Candidate inventory: 6,664 files.
- Persisted the already-enabled three review flags in ignored local `.env`, so a
  normal Compose restart retains Discussion preparation, Phase 5 cases and Claim
  assessment. The existing unlimited local daily usage setting is retained.
  This file is not part of the publication; checked-in defaults remain off.
- Fixed the Hosting deployment script's failure exit: native Windows Node 24.3.0
  crashed with exit code 3221226505 when `process.exit(1)` interrupted HTTP-handle
  cleanup. Setting `process.exitCode = 1` preserves failure semantics and allows
  normal cleanup. The existing upload-abandonment/no-release tests now pass on
  Windows and Linux; no actual Hosting request was made.
- Updated the cloud handoff and script inventory, and corrected current guide
  links/text. Historical implementation/acceptance records remain dated evidence.

## Verification

| Check | Observed result | Evidence under local `artifacts/` |
| --- | --- | --- |
| Locked API Docker build and offline suite | 5,470 passed; one dependency deprecation warning | `prepush-api-build.log`, `prepush-api-tests.log` |
| Frontend full production build gate | Contracts, formatting, lint, TypeScript, 185 unit tests and build passed | `prepush-frontend-integration.log`; fresh contracts/format checks also passed |
| Pinned browser suite | 74 passed, 4 opt-in skips | `prepush-browser.log` |
| Isolated production HTTP path | 10 passed through browser, Nginx, API and ERE fixture | `prepush-frontend-integration.log` |
| Pulumi programs | All seven programs: API 7, web 18, RAG 4, data 17, auth 11, ERE 26, CI 12 tests passed (95 total) | `prepush-linux-*-test.log` |
| Native Windows Hosting tests | 18 passed after exit cleanup fix | `prepush-apps-pulumi-windows-fixed.log` |
| Python lint and test-lane assignment | Passed | `uvx ruff@0.17.6 check .`; `scripts/test_lanes.py check` |
| Exported/generated contracts | Passed | `scripts/export_contract_schema.py --check`; frontend `contracts:check` |
| Runtime artifact boundary | API image passed, 133 first-party files, no forbidden payloads | `prepush-api-runtime-audit.json` |
| Dependency advisory policy | Passed; five low/moderate advisories, no unexcepted high/critical | `npm --prefix apps/web run audit:check` |
| Shipped Nginx image scan | Zero high/critical findings with the CI-pinned Trivy image | `prepush-security/container-scan.json` |
| Candidate data inventory | 6,664 files passed in isolated candidate | `prepush-data-integrity.log` |
| Credential-pattern scan | No common credential signatures found in selected files | Scoped local scan; does not certify absence of every possible secret |

Pulumi tests use mocks and fake HTTP services. The isolated browser integration
uses fixture providers, not cloud execution. No new paid model batch ran during
this review; prior actual provider outputs remain in the Option A record. The
four browser skips are opt-in real-provider cases, not silently passed tests.

The first Linux infrastructure harness omitted the sibling compiled ERE pipeline
spec and failed accordingly; including the committed spec made all 26 ERE tests
pass. A direct Linux bind-mount run against Windows `node_modules` also hit child
process timeouts; final Linux tests use clean locked installs on the container's
filesystem. These setup failures were not bypassed or treated as passing.

## Docker, Pulumi and dependencies

Existing API Docker COPY rules include the new modules and shared contracts;
its locked runtime build succeeds. Existing web Docker rules compile the new
components/CSS and generated types; production browser integration and image
security scanning pass. No additional dependency, Dockerfile, port or resource
change is required for these features.

The API Pulumi program passes `phase5ReportsEnabled` and `claimAssessmentEnabled`
to both API and private workers. Tests reject missing infrastructure/provider/
preparation prerequisites and confirm matching worker/API values. Compose likewise
supplies consistent settings to API, Discussion worker and Claim worker. Cloud
runtimes reject the local-only unlimited daily-usage setting. The web stack's
source hashing includes the new assets; it needs no separate feature flag.

Follow the [updated deployment handoff](../../../../infra/runbooks/discussion-cloud-handoff.md).
Publish matching API/worker/frontend contracts, drain active jobs before runtime
identity changes, retain the durable state, and capture old digests/releases/flags
for rollback. No actual stack state, IAM, quota or deployed-provider readiness was
verified here; those are deployment checks, not claims made by local tests.

## Next publication action

When Harel requests the push, recheck the branch remote and working diff, inspect
`PHASE5_PUBLICATION_FILES.txt`, stage that explicit list, commit and push this
branch, then wait for hosted Tests on the exact new SHA and fix any failure.
A passing earlier branch run cannot establish CI for this uncommitted candidate.
The local app remains available at http://127.0.0.1:5175.

Residual product concerns: grounding/stance classification and unrestricted prose
meaning remain imperfect. The new presentation does not turn an unassessed
relationship into correlation or causality, or an unassigned opposing case into
agreement. Those limits are documented, not closed by this readiness review.
