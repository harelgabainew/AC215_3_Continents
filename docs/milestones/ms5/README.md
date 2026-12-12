# MS5 engineering and deployment

Maintained record, December 12, 2026. These changes address engineering gaps in the
[official MS5 requirements](https://harvard-iacs.github.io/2026-AC215/milestone5/).
They do not establish completion of the course video, blog, forms or submission.

| Requirement | Implementation | Verification status |
|---|---|---|
| Backend coverage at least 70% | CI gate, combiner defaults, local recipe | Main CI passed: 93.18%; 60% fails and exactly 70% passes boundary tests |
| API integration on every PR | Browser -> Nginx -> actual FastAPI/ERE, recorded providers | PR #51, main and the initial documentation/evidence-only revision of PR #52 passed |
| Separate training tests in CI | Locked CPU Docker job and reranker Pulumi matrix | 72 pipeline/package tests and two mock infrastructure tests passed locally and in CI |
| Main releases deploy to GKE | Wait for exact-SHA full CI and applicable service deployments; carry changes since the last successful GKE release | Automatic main-push deployment, missing-service dispatch and live readiness checks passed |
| Code/data-triggered training and model refresh | Existing full Vertex pipeline; confirmed publication and GKE manifest checks | Main-push training, all 12 Vertex tasks, publication and automatic post-training sync passed; identical model correctly required no restart |
| Scaling and authenticated Claim/Discussion | Bounded live demonstration and hosted checks | API 1 -> 2 -> 1, health 200 throughout; Claim and all Discussion stages completed; unresolved checks remain explicit |
| Actual deployment and coverage gaps | Runbook and dated untested-code inventory | Live topology checked after release e659e740 and model publication, including Cloud Run standby and the enabled GKE reconciler; original 264d50c4 coverage inventory retained |

See the [live release evidence](evidence/release-2026-12-12/README.md),
[release runbook](../../../infra/runbooks/ms5-release-automation.md) and
[coverage gaps](UNTESTED_CODE.md). The hosted website uses GKE: API, worker, Chroma,
RAG and ERE in namespace `antagonist`, with active reranking. Cloud Run remains
the image/configuration source read by the GKE Pulumi stack.

Coverage measures exercised code. The existing model gate uses development data;
it is neither held-out semantic acceptance nor a comparison with the deployed
incumbent. ERE remains statistical context, not causal evidence. The finished
MS3 audit and its original target are preserved.

The full cloud run reproduced the deployed model, so its automatic GKE check
exercised the no-change path. Changed-manifest rollout and failure/race handling
are covered by offline tests; this receipt does not claim a live model replacement.
