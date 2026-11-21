# Approved v1 RAG artifact preparation — November 21, 2026

The existing `cross-encoder-16cd8f0835fdc919` export was packaged, tested and
published to the existing shared project's Artifact Registry. No Pulumi state,
Cloud Run service, Chroma ingestion, Firebase deployment or generation provider
was changed/called by this preparation. Team Pulumi access still blocks the
actual cloud preview and model promotion.

Prepared immutable serving reference:

```text
us-central1-docker.pkg.dev/the-antagonist-513806/antagonist-data/rag@sha256:c6b9d606e4f084fa2bb635751f091408ecb5c917209a90744c5b5d86dfc5200f
```

The unique tag is `sha256-c6b9d606e4f084fa2bb635751f091408ecb5c917209a90744c5b5d86dfc5200f`.
The existing `latest` tag was not overwritten. The
[registry publication](registry-publication.json) and independent
[registry metadata check](registry-verification.json) record the same digest;
upload completed at 12:00:54 UTC. The temporary Docker credential directory was
outside the repository and removed after publication; no bearer token was logged.

| Check | Observed result |
|---|---|
| [Model-bearing Docker build](build.log) | Succeeded; pinned embedding cache plus eight explicitly copied model export files; full approved manifest checked during build |
| [Source/image manifest](candidate.json) | All 16 application/config files match the working tree; packaging/validation manifest `d76ff6dfd2dad18555765fd51a6e9dfe001d49f2ed5323996343c71dbfd3550f` |
| [Runtime artifact audit](runtime-audit.json) | 79 application/cache/model files inspected, no forbidden evaluation/test/golden/credential paths; third-party dependency tree excluded |
| [Actual offline models](offline-model-parity.json) | Network disabled; three frozen parity cases match existing weights/scores/guarded order; pinned embedding loads and encodes locally |
| [Local serving image readiness/search](local-readiness.json) | Same image against existing local Chroma: 1,000 series, 1,288 chunks, active approved v1 model, five semantic candidates with actual applied-reranking receipts |
| [Existing cloud readiness](cloud-existing-readiness.json) | Authenticated GET at 11:56:42 UTC returned 200 in 48.226 s; same catalog, embedding revision, document version and counts, but cloud reranker remains off |

The local check uses FastAPI's HTTP TestClient inside the exact runtime image,
including its real startup/model loading and existing Chroma connection. It is
not a Cloud Run startup/latency test. The cloud readiness timing is one observed
request; its cold/warm state was not established. Matching index identities
supports reusing the existing collection for this model-only deployment, with
cloud readiness/search verification still required after promotion.

These are reused frozen model-parity examples, not a fresh independent retrieval
benchmark or Discussion semantic acceptance. The model remains a relevance
ranker, and scores are not factual probabilities. Existing policy
`preserve-rules-dollar-basis-v2` is unchanged.

Validation harness corrections were retained: [first local attempt](local-readiness-attempt01.json)
used `reranker` instead of the actual search response key `reranking`; the second
attempt passed with no runtime change. Its [original log](local-readiness-attempt01.log)
and [successful log](local-readiness-attempt02.log) remain. The first offline
parity command completed successfully and emitted its JSON receipt, but Windows
could not decode part of the model-progress stderr using CP1252; subsequent
captures explicitly use UTF-8. Registry verification initially expected full
tag references, while the API returns short tags; the corrected exact-URI check
is recorded in its receipt. None of these required model or application changes.

See the [existing-team deployment handoff](../../../../../../../infra/runbooks/discussion-cloud-handoff.md)
for required state access, preview scope, monitoring and rollback identities.
