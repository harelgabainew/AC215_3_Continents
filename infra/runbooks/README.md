# Operations

## Start and diagnose

| Task | Guide |
| --- | --- |
| Try the built-in examples without credentials | [Offline application](../../demo/offline/README.md) |
| Start local services against providers | [Startup and checks](startup.md) · [Credential setup](credentials.md) |
| Investigate startup, provider or network failures | [Troubleshooting](troubleshooting.md) |
| Investigate a worker error or queue delay | [GKE monitoring and triage](gke-alerts.md) |
| Restore the index or model artifacts | [Recovery](restore.md) |

## Deploy and verify

1. Review [cloud responsibilities](../README.md) and [the release process](ms5-release-automation.md).
2. Distinguish the manually managed [cluster](../gke/pulumi/README.md) from [automatic application deployments](../gke-apps/pulumi/README.md).
3. For a changed provider, follow the [preparation](preparation-rollout.md), [Discussion](discussion.md) or [ERE](phase6-model-rollout.md) checks before enabling callers.
4. Compare observations against the [dated release receipts](../../docs/milestones/ms5/README.md). Verify access with a signed-in account separately from the public smoke checks.

The [Cloud Run handoff](discussion-cloud-handoff.md) and [temporary preview](share-preview.md) describe specific alternate environments. The deployed web app uses the GKE gateway.
