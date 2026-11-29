# Discussion on the dev cloud stack: deployment record

**Observed:** November 29, 2026, 06:00 to 06:13 UTC.  
**Scope:** one settings change to `antagonist-api/dev`, applied by the deploy
workflow, then read-only `gcloud` checks. This is not the hosted acceptance in the
[operations runbook](../../../../../infra/runbooks/discussion.md#validation-and-promotion).  
**Decision:** Pam, November 29, 2026. Not reviewed by Harel.

## Change

| Item | Value |
|---|---|
| Pull request | #31, commit `d180ed5`, merge commit `c61aa92`, merged 06:00:37 UTC |
| File | `services/api/pulumi/Pulumi.dev.yaml`, 19 lines added |
| Profile | v6 values from the [cloud handoff](../../../../../infra/runbooks/discussion-cloud-handoff.md): Vertex `gemini-3.8-flash`, location `global`, 240 s, 8,192 output tokens, 65,536 context tokens |
| Switches | `discussionEnabled`, `discussionDispatchEnabled` and `discussionSynthesisEnabled` are `true`; `discussionReconcilerPaused` is `false` |
| Limits | defaults: 2 active jobs, 20 submissions a day |
| Alerts | 2 policies created, disabled; existing email channel |

Departures from the November 21 runbooks:

- One step. The handoff provisions with every flag off and enables after hosted checks.
- Synthesis is on before the semantic gate in the operations runbook is satisfied.
- No `imageDigest` pin. The deploy built the image from `main`. The November 21
  reviews ran on the v6 image (`api@sha256:edfc443c…`), not on this source.

## Preview and apply

| Step | Result |
|---|---|
| `pulumi preview --diff` with the new file, `main` at `0a836d1`, Pam's machine, before the merge | 34 to create, 2 to update, 15 unchanged; no deletes, no replacements |
| The same preview with the unchanged file | the same 2 updates (API image and API service) |
| Deploy API run `46231558985` on `c61aa92` | `up` 06:02:08 to 06:11:29: 34 created, 2 updated, 15 unchanged, 8m15s. Smoke test passed |
| Tests run `46231558933` on `c61aa92` | passed |

## Cloud state after the apply

Read with `gcloud` at 06:12 to 06:13 UTC, project `the-antagonist-513806`, region `us-central1`.

| Resource | Observed |
|---|---|
| API | revision `antagonist-api-00021-nxk`; `DISCUSSION_ENABLED`, `DISCUSSION_DISPATCH_ENABLED` and `DISCUSSION_SYNTHESIS_ENABLED` are `true`; store `firestore` |
| Worker | `antagonist-api-discussion`, revision `antagonist-api-discussion-00001-gfz`; 1 CPU, 1 GiB, concurrency 1, 0 to 2 instances |
| Worker invokers | the task and reconciler service accounts only |
| Image | API and worker both run `antagonist/api@sha256:31909b79617d417c2f42b4f8203d9f1268141e6c45c318e96ae4117e63e74122` |
| Database | `antagonist-api-discussion-jobs`, Firestore Native, delete protection on |
| Queue | `antagonist-api-discussion`, running |
| Scheduler | `antagonist-api-discussion-reconcile`, enabled, every minute; `POST /internal/discussions/reconcile` returned 200 at 06:12:00 |
| APIs first enabled by this apply | `firestore.googleapis.com`, `cloudtasks.googleapis.com` |

## First job

Pam submitted one discussion from the cloud app's Discussion tab at 06:14:39 UTC.
From Cloud Logging, without source text:

| Item | Observed |
|---|---|
| Job | `8b35c190eed07ea140834ed48017dc30`, 1 source (a main post, no comments) |
| Stages | `classify:post` 2.4 s, `verify:post` 9.1 s, `assemble` 0.3 s, `support` 16.4 s, `oppose` 19.3 s, `arbiter` 14.8 s; all `completed` |
| Elapsed | about 2 minutes from submission to the last stage (06:16:36) |
| Retry | one task delivery returned 503 at 06:15:50, after a `discussion_next_dispatch_pending` warning; Cloud Tasks retried and `oppose` started at 06:16:01. Cause not investigated |
| Polling | the browser polled the job with 200 responses until 06:16:43 |

Pam reported afterwards that it works on the Discussion side in the browser, and that
Perspectives on the Single claim side still does not.

This is one job by the stack owner. The generated text was not reviewed for quality.

## Not changed

Single claim has no generated cases. Its **Compare the cases** step shows a notice that
points to the Discussion tab
([`ArgumentWorkspace.tsx`](../../../../../apps/web/features/workspace/ArgumentWorkspace.tsx)),
the analysis route calls no case generation, and its response contract has no field
for cases. Case generation exists only in the Discussion job stages.

## Not verified

- The hosted checks in the operations runbook: Firebase/CORS ownership, task OIDC,
  isolation between users, cancellation, duplicate delivery, lease recovery, retention.
- Alert delivery and cost in the cloud.
- The reranker promotion and frontend steps of the handoff. They are not part of
  this change; cloud reranking stays off.

## Turning it off

Set the switches to `false` in `services/api/pulumi/Pulumi.dev.yaml` and merge.
Do not remove `discussionInfrastructure`: the database and queue are protected
and the worker has deletion protection, so the API deploy fails instead of
deleting them.

## Access alternative considered

Giving Harel access to apply the handoff himself was not chosen:

- The Pulumi organization is on the free plan: 1 member, maximum 1 (read from the
  organization metadata on November 29). Pulumi's pricing page that day lists the
  cheapest plan with more members, Essentials, at US$40 a month.
- His Google account is Editor on the project; the handoff lists five permissions
  Editor lacks.
- Settings applied from a laptop and not merged are removed by the next automatic
  API deploy.
- It is not needed: `deploy-api.yml` applies the checked-in settings with the
  repository's Pulumi token and deploy identity.
