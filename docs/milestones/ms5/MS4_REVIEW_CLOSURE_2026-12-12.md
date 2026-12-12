# Javier MS4 review closure: local implementation and verification

Date: December 12, 2026. Worktree: `antagonist-ui-review-20261212`, branch
`qa/final-submission-2026-12-12`, base `00094b1e746faf21abee816003dd487b24a7db64`.
**No commit, push or cloud change was made.** The original OneDrive checkout
was not edited. Existing QA/AI-example work was preserved and backed up before
these changes. This report covers the requested engineering items, not the video,
blog, final submission or guaranteed grading outcome.

## What changed

| Requested item | Implementation and effect | Status |
| --- | --- | --- |
| Jev abstention and confidence | Shared `JEV_MIN_PROBABILITY` replaces scattered 0.65 literals. Default unchanged. Uncertain type/assertion/negation stops verification before retrieval; weak public Discussion labels become unclear/null. Opinions/forecasts are not numerical facts. | Locally implemented and tested |
| Offline one-command start | `just up` and `just ms4-up` default to an isolated fixture API and the real UI. Bundled examples, actual routes/workers, cached evidence, saved reports, automatic smoke checks and conspicuous offline labels. Live providers require explicit `ANTAGONIST_MODE=live`. | Clean-source startup and browser checks passed |
| API security | Shared atomic per-account/IP admission, 429/Retry-After, trusted-proxy handling, fail-closed admission on storage failure; hosted API rejects missing Firebase auth. Existing CORS and job ownership remain enforced. | Controlled security checks passed; not deployed |
| Saved history and null fields | Firestore adapter roundtrip through a recreated authenticated API; null model/reranking fields retained; another account gets 404. Desktop/mobile reopen both analysis types through History. | Verified locally; no migration needed |
| Working GKE alerts | Two Pulumi policies target the real GKE queue and Kubernetes API/worker logs, using the existing notification channel. | Resource graph tests passed; cloud activation blocked |

Source map: [confidence policy](../../../ml/src/antagonist_ml/inference/confidence.py),
[argument routing](../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py),
[Discussion labels](../../../services/api/src/antagonist_api/discussion/engine.py),
[rate limiting](../../../services/api/src/antagonist_api/rate_limit.py),
[startup selector](../../../scripts/start_app.py),
[offline Compose](../../../compose.offline.yaml),
[offline adapter/fixtures](../../../demo/offline/README.md),
[GKE policies](../../../infra/gke-apps/pulumi/monitoring.js).
These are isolated additions and small integration edits, not a pipeline rewrite.

The plain-HTTP Docker browser scenario also found a Claim submission crash:
`crypto.randomUUID()` is unavailable on that origin. Claim and Discussion now use
the same `crypto.getRandomValues` idempotency-key helper. Secure random keys and
retry reuse are retained; no server auth or request contract changed.

## Validation

The [verification summary included with this candidate](evidence/ms4-review-2026-12-12/verification.json)
records commands, outcomes and source/log hashes for submission. Full local receipts
are under `artifacts/ms4-review-closure-20261212/`; those are ignored test artifacts,
not published CI results. Counts overlap where suites were rerun;
do not sum them into a fabricated total.

| Check | Result | Receipt |
| --- | --- | --- |
| Before-change focused API baseline | 272 passed in cached Linux image | `baseline-docker.log` |
| Full API lane after final production changes | 5,716 passed in locked Linux image | `api-final.log` |
| Final focused security/auth/Firestore/confidence tests | 110 passed, including additional regression cases | `final-targeted.log` |
| Frontend contracts, formatting, lint, types, unit tests and build | Passed in Docker build; 233 unit tests | `offline-final.log` |
| Existing desktop/mobile browser regressions | 156 passed; 4 live-provider opt-ins and 2 separately run offline cases skipped | `browser-final.log` |
| Real offline desktop/mobile Claim and Discussion reports/history | 2 passed on clean-source stack with retries disabled, no API response mocks | `offline-browser-confirmed.log` |
| GKE Pulumi resource graph | 25 passed, including filters, queue, channels and proxy configuration | `gke-tests-2.log` |
| Live Compose configuration | All eight services render with matching settings and loopback ports; no providers called | `live-compose-config.log` |
| CI/release workflow assertions | 45 passed | `ci-final.log` |
| Fresh-source offline boot | Passed from a clean copy of tracked/candidate files, no `.env`, credentials or downloaded model artifacts, new volume and separate project | `fresh-final.log` |
| Cached-image startup and standalone smoke | `just up`, `just ms4-up` and `just smoke` passed | `offline-up-cached.log`, `offline-compose-4.log`, `just-smoke.log` |
| Restart and network isolation | Saved Claim/Discussion payload hashes unchanged; no provider credentials; outbound connection blocked | `offline-restart.json` |
| Existing public GKE API, read-only check | Anonymous Claim submission and history read both return 401 | `public-api-before.json` |

Ruff, lane ownership and whitespace checks pass. Schema export produced no JSON
schema drift: the existing analysis enum already includes `fixture`; Discussion's
Python validator now permits that labelled mode while the live frontend rejects it.

The Windows native API run exposed two test failures because Windows reports a
closed socket as `ConnectionAbortedError`; the test now recognises that exception
without changing deadline/cancellation requirements. Its focused rerun passed.
Native Windows frontend checks passed through 233 tests and compilation but the
Node process hit a libuv shutdown assertion. The pinned Linux Docker frontend
gate completed successfully; no dependency upgrade was introduced for this host issue.

The offline browser test initially raced automatic Claim assessment by reloading
early and expecting a manual generation button. It now waits for the normal
automatic report before checking saved history; desktop and mobile pass with
retries disabled. Offline startup also explicitly recreates its two containers
to avoid serving an older image after a local cached rebuild, preserving the volume.

CI now includes offline startup and its real browser/history scenario in the
existing integration job. **Remote GitHub CI has not run these unpushed changes.**
The earlier 93.22% coverage measurement belongs to the preceding QA candidate;
coverage was not remeasured for this addition and is not claimed as a new result.

## Cloud alert blocker

Read-only Cloud Monitoring inspection found an enabled Cloud Run error policy
and two disabled Cloud Run Discussion policies. None covers GKE. The existing
email channel is enabled. A targeted two-policy Pulumi preview failed because its
deployment identity lacks `secretmanager.versions.access` while reading existing
live provider versions. No update was applied. Details and the narrowly scoped
preview command are in [the alert runbook](../../../infra/runbooks/gke-alerts.md).

Use the project's existing authorized deployment identity to complete the
preview/application, then read back policy state and validate notification delivery.
Authentication alone does not prove IAM permission; do not grant broad access just
to bypass the failed preview. Email receipt and live GKE rate-limit behaviour
remain unverified until deployment and an appropriate cloud check.

## Important limits and next step

- The 0.65 floor is a configurable operating policy, not a statistically calibrated
  truth probability. No tuning or new held-out semantic acceptance claim was made.
- Offline mode replays cached extraction/retrieval/model receipts. It does not run
  embedding or reranker inference. Initial image builds need package/base-image
  downloads; cached-image runtime needs no providers or outbound API connectivity.
- Firestore stores server-owned reports; the UI's history index is browser/account
  scoped. Cross-device history was not added. Current nullable fields work;
  unimplemented multi-domain citation formats were not invented or accepted.
- The enabled Cloud Run policy does not satisfy the GKE alert requirement. That
  item remains open until deployment and delivery verification.

Next: review this local candidate, resolve the deployment-identity permission,
then publish through normal CI/CD and verify the exact deployed revision. No
large refactor or additional model tuning is needed to release these safeguards.
Configuration details are in [the engineering guide](../../engineering/ms4-review-safeguards.md).
