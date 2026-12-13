# Claim and Discussion preparation rollout

The [current service profile](../../services/api/pulumi/Pulumi.dev.yaml) enables both preparation features. GKE runs the worker and reconciliation schedule. The Cloud Run service and its paused reconciler provide standby configuration. An isolated rollout must distinguish which backend owns the current queue.

## Check compatibility

1. Read [Claim](../../docs/architecture/claim-preparation-flow.md) and [Discussion](../../docs/architecture/discussion-preparation-flow.md) capability responses with a compatible client.
2. Verify the API and worker use the same code, preparation settings, admission policy and provider configuration. Inspect the Pulumi preview and deployed image digests.
3. Verify identity and task audience, storage ownership, queue delivery and reconciler connectivity. Observe a bounded session before declaring the feature operational.
4. Exercise an evidence-first submission and one recovery round. Reopen the saved session. Check that earlier facts survive clarification, cancellation or unavailable optional output.

## Rollback

Preserve records and account for open jobs before changing the worker fingerprint or the selected backend. Deploy compatible readers before changing writers. Revert feature flags and the affected application release through the [normal release path](ms5-release-automation.md). Keep historical readers available while stored sessions can reference them.

The [first local batch and activation steps](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/infra/runbooks/preparation-rollout.md) and [earlier deployment record](../../docs/milestones/ms4/documents/RELEASE_RECORD.md) retain their original scope.
