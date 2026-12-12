# Martin UI integration — December 12, 2026

This record describes the integration candidate and its local validation before
publication. GitHub CI and deployment runs for the final main commit are separate
release evidence; the results below do not establish a hosted deployment.

## Integration boundary

The candidate merges Martin's `UI` commit
`10bbc538e4f8a4f7dfa86b11efa7c20656cadd62` into current main
`c77c517d8b1487bfbd1c382044f41f8e1237789b`, preserving both histories. The merge
has no textual conflicts. It was prepared in an isolated worktree; the original
checkout and all 30 pre-existing edited tracked files were hash-checked unchanged.

Martin's changes add the public landing page, move the workspace to `/app`, add
account/API-scoped browser History, restyle Claim and Discussion results, show
Discussion cases before the arbiter, and improve the display of existing ERE
receipts. They do not introduce a new verification engine or change factual gates.

The combined tree preserves main's backend services, ML implementation, contracts,
scripts, workflows, GKE infrastructure, data manifest, frontend dependency locks
and Dockerfile, and Pulumi programs/configuration. In particular it retains the
current Nginx security pin and MS5 CI/release automation. Two unrelated Python test
comment edits from UI were excluded. Upstream font license text is preserved.

## Three compatibility fixes

1. **Legacy Discussion restoration.** `api/discussion-client.ts` reads the former
   API-scoped session bookmark only when there is no explicit Claim/Discussion
   link. The workspace fetches the job through the existing authorized GET, then
   migrates its ID into the URL and History. No new job is submitted. A 401 retains
   the bookmark/link for sign-in recovery; 403/404/410 discard inaccessible IDs.
   Invalid IDs, other API origins and unavailable browser storage are handled.
2. **Read-only Claim reopening.** `ClaimRecoveryWorkspace.tsx` automatically
   starts assessment only for a session submitted in the current workspace.
   Reopened results display saved assessments or poll already running work. A
   finished result without assessment offers **Generate assessment**. Explicit
   generation retains the backend's revision and idempotency checks. Reloading
   during recovery continues that recovery but requires an explicit assessment
   action afterward. Fresh submissions still assess automatically after checks
   and the optional recovery decision.
3. **Current visual references.** Desktop/mobile input, Claim review, evidence map
   and drawer references were regenerated and visually reviewed separately on
   Linux and Windows using the locked Playwright version. Screenshot tolerances
   and behavior assertions were not relaxed.

Existing root `/?preparation=...` links redirect to the new workspace and preserve
their session identity. Tests verify this with a competing legacy Discussion
bookmark and verify that reopening does not submit either type of job.

## Local verification

| Check | Result | Evidence scope |
| --- | --- | --- |
| `npm run check` | 228 unit/render tests passed; contracts, formatting, lint, TypeScript and production build passed | Frontend code and static routes |
| `npm run audit:check` | Passed | Locked dependency advisory policy |
| Full pinned Linux browser suite | 154 passed, 4 skipped | Desktop/mobile workflows with intercepted providers; skipped tests require opt-in live API configuration |
| Targeted Windows browser suite | 52 passed | Saved results, recovery, assessment, navigation and visual references |
| Isolated frontend integration | 11 passed | Built Nginx → FastAPI → ERE with recorded external provider responses |
| Pre-release GKE observation | API health 200; API, worker, RAG and ERE each ready; confirmed reranker loaded | Existing deployment at observation time, before this UI release |

The unmodified merge rehearsal first exposed two stale visual tests and the two
restore gaps. The final checks above include regression coverage for those gaps.
No model training or new model-quality claim follows from these UI checks.

## Publication and rollback

Publish the candidate through a PR, require successful CI, then validate the exact
resulting main commit. Existing release workflows wait for successful main CI
before Pulumi applies Firebase Hosting, then GKE apps and their smoke tests.
UI-only changes do not request retraining. Verify the hosted landing page, `/app`,
saved links and History separately from fixture tests.

If rollback is needed, revert the integration merge through normal reviewed main
CI/release automation. Do not reset main or restore older backend/infrastructure
files from the UI branch. The server contracts and stored job formats are unchanged.
