# Operating Discussion jobs

For the complete local application follow [startup](startup.md). For hosted checks use [the GKE application runbook](../gke-apps/pulumi/README.md). The API and worker share a build, while each runs its own entry point.

## Local startup

Use `just up` for browser, worker and persistence checks with exact fixtures. Use `just up-live` for provider-backed behavior. `just discussion-up` and `just discussion-vertex-up` select narrower development profiles. Confirm the active job store, model availability and budget before submitting live content.

## Bounds and recovery

The [job guide](../../services/api/src/antagonist_api/jobs/README.md) describes leases, idempotency, budgets, the outbox and error records. A successful admission acknowledges a saved request. Wait for terminal state before evaluating completeness. Inspect classification, source verification, assembly and each report separately. A user can have outstanding work while a job is waiting for clarification.

The [admission guide](../../docs/architecture/discussion-preparation-flow.md#admission-errors-and-daily-limits) distinguishes owner limits, shared capacity and provider reservations. Avoid blindly resubmitting a job after a timeout. Use the saved ID and check for completed facts first.

## Cloud resource ownership

The serving resources are the GKE worker, dedicated Firestore database, task queue, scheduler and Google service identities. The [Cloud Run stack](../../services/api/pulumi/README.md) supplies image and configuration inputs. Its reconciler is paused. The [earlier Cloud Run procedure](discussion-cloud-handoff.md) records the original setup.

## Validation and promotion

Use `just test-api`, `just test-e2e` and `just test-infra` for separate lifecycle, browser and mocked infrastructure checks. `just coverage` enforces 70% backend line coverage. Provider-backed validation uses an explicitly selected environment and incurs provider usage.

For a signed-in test, submit a bounded, non-sensitive Discussion. Record the release SHA, source count, terminal status, available role outputs and reason codes. Reopen the job. Confirm another user cannot retrieve the stored record in an isolated authorization test. Use the [recorded example](../../docs/milestones/ms5/evidence/release-2026-12-12/README.md) for the distinction between a complete set of reports and a partial factual result.

## Monitoring and rollback

Inspect the [GKE policies](gke-alerts.md) and identify the affected backend before changing anything. A Cloud Run alert setting does not describe the GKE policies. For release rollback, use [release automation](ms5-release-automation.md). Retain job documents and configuration versions. Historical validation budgets and escalation steps remain in the [original operator notes](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/infra/runbooks/discussion.md).
