# ERE model context and reranker rollout

[Service flags](../../services/ere/pulumi/Pulumi.dev.yaml) enable historical model context. The [API configuration](../../services/api/pulumi/Pulumi.dev.yaml) selects it for eligible relationships. The hosted RAG service applies active ranking. For changed weights follow the separate [training and publication procedure](ms5-release-automation.md).

## Matched application release

Deploy compatible ERE readers before API and worker writers. Keep v1 bundle support for saved reports. Confirm v3 readiness, then use a bounded signed-in request with eligible historical measures. Inspect factual checks, actual series, aligned dates, fit size and missing-data behavior. A service probe alone cannot establish a valid fit.

Verify the same image and configuration in the GKE application deployment. A Cloud Run update does not alone confirm serving traffic. Review [the historical staged sequence](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/infra/runbooks/phase6-model-rollout.md) when reproducing that earlier checkpoint.

## Logs and evidence

Use correlation IDs, stage statuses and safe reason codes. Keep raw user content and provider keys out of shared evidence. Record the release SHA, serving image, model version, sample size and uncertainty status alongside a receipt.

## Independent rollback

Disable API `ereModelContext` before disabling ERE's capability. With
`ereOnDemand=false` this restores the frozen v1 route; existing new results remain
readable. Disable reranking with `rerankerMode=off` independently. Optional-service
failure must preserve completed factual results and evidence navigation.
Retain previous immutable service revisions/digests and frontend artifacts until
hosted acceptance passes; use the observed revision identities as the initial
rollback reference, then recheck immediately before deployment.

Do not retire bundle buckets, pipeline resources or historical readers in this
change. Any retirement requires a separate state-aware preview and retention plan.
