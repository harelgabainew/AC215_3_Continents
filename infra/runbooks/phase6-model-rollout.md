# Phase 6 model rollout and rollback

Prepared December 1, 2026. The authorized release is now merged; deployment and
hosted acceptance receipts are in the
[release record](../../docs/milestones/ms4/documents/RELEASE_RECORD.md).
The sequence below remains the rollout/rollback procedure. No state deletion is
part of it; the earlier local report remains a dated validation record.

## Matched application release

Publish API, both private workers, ERE and web from the same reviewed source.
The additive `ere_model` envelope uses `ere-service-3.0` and `ere-model-fit-1`;
deploy new readers before enabling writers. Old v1/v2 records remain readable.
Runtime identity includes ERE flags and the agent prompt/context settings.
Drain active jobs before changing worker identities; retain durable stores,
saved evidence, Chroma and model volumes. Never clear saved jobs to upgrade.

1. Build/test the API runtime, ERE runtime/cloudrun, web runtime/browser and RAG
   `cloudrun-reranker` targets with locked dependencies. The latter requires the
   original verified artifact context and manifest SHA. Keep the promoted ERE
   bundle/pipeline resources and their data.
2. Preview the ERE stack with `onDemand=true`, `modelContext=true`. This exposes
   FRED only through the existing secret reference/runtime identity and changes
   the startup probe to `/api/v3/ready`. Readiness checks configuration, not FRED.
   Review CPU/memory and acquisition timeout; do not use state deletion commands.
3. After authorized ERE deployment, verify authenticated v3 readiness and actual
   fitting, including a refusal. Review the immutable digest and logs.
4. Deploy compatible API/workers/web with `ereModelContext=false` first. Then
   enable `ereModelContext=true` on the API stack. Its stack reference requires
   `modelContextEnabled=true` from ERE. `ERE_AUTH=google-id-token` and private
   invoker grants remain required. Do not send a browser Firebase token to ERE.
5. Keep API and both worker flags, prompt versions and context limit aligned.
   Generation context allowance is now 131072 conservative token-reservation
   units; request/output caps remain 180KB/8192 tokens. This is separate from
   spending limits and does not reset prior usage. Jev and Vertex remain separate
   provider accounts. Local ERE validation used 35s total / 25s acquisition.
6. Submit hosted Claim and Discussion examples, then one recovery, and reload
   saved results. Check per-source receipts, factual gates, ownership and agent
   citations. Missing CPI/UNRATE October 2025 observations currently cause a
   deliberate missing-data refusal; do not fill them merely to force a result.
7. Promote RAG independently, initially **shadow**. Verify real checkpoint load,
   search, proposed/applied order and unchanged documents. The measured comparison
   does not justify active promotion. No retraining is part of this release.

## Logs and evidence

Cloud Run filters, with the reviewed revision added to each query:

```text
resource.type="cloud_run_revision"
(jsonPayload.message="ere_model_completed" OR jsonPayload.message="ere_relationship_completed" OR jsonPayload.message="ere_relationship_skipped")
```

```text
resource.type="cloud_run_revision"
resource.labels.service_name="antagonist-rag"
(jsonPayload.message="reranker_shadow" OR jsonPayload.message="reranker_active" OR jsonPayload.message="reranker_outcome" OR jsonPayload.message="reranker_unavailable")
```

Link
API/worker `analysis_id`/`link_id` to ERE `correlation_id`; reranker query hashes
identify requests without exposing submitted text. Check success, disabled,
ineligible/blocked, busy, timeout, acquisition failure and invalid-response paths.
Build log-based counts by bounded outcome/reason, plus duration distributions;
keep IDs in logs, not metric labels. Existing dashboards/alert resources remain
unchanged; new hosted charts and alert-channel review remain rollout work.

The December 1 inspection verified access as `hag046@g.harvard.edu` and existing
v1 ERE events across API/worker and ERE. That pre-release inspection did not verify
v3 or reranker execution in Cloud Logging. Its historical baseline revisions were:
API `antagonist-api-00021-nxk`, Discussion `antagonist-api-discussion-00001-gfz`,
ERE `antagonist-ere-00008-45z`, RAG `antagonist-rag-00009-xjv` (reranker off).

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
