# MS5 engineering and deployment

Maintained record, December 12, 2026. These changes address engineering gaps in the
[official MS5 requirements](https://harvard-iacs.github.io/2026-AC215/milestone5/).
They do not establish completion of the course video, blog, forms or submission.

| Requirement | Implementation | Verification status |
|---|---|---|
| Backend coverage at least 70% | CI gate, combiner defaults, local recipe | Boundary regression: 60% fails, exactly 70% passes; final CI pending |
| API integration on every PR | Browser -> Nginx -> actual FastAPI/ERE, recorded providers | Includes Markdown-only PRs; live checks separate |
| Separate training tests in CI | Locked CPU Docker job and reranker Pulumi matrix | Initial local: 72 pipeline/package tests and two mock infrastructure tests pass |
| Main releases deploy to GKE | Wait for exact-SHA full CI and applicable service deployments | Automatic cloud receipt pending publication |
| Code/data-triggered training and model refresh | Existing full Vertex pipeline; confirmed publication and GKE manifest checks | Strict positive MRR@5 threshold unchanged; cloud automation receipt pending |
| Scaling and authenticated Claim/Discussion | Bounded live demonstration and hosted checks | Scaling and Claim baseline passed; Discussion final report in progress |
| Actual deployment and coverage gaps | Runbook and dated untested-code inventory | Baseline main 264d50c4, December 12 |

See the [live baseline evidence](evidence/release-2026-12-12/README.md),
[release runbook](../../../infra/runbooks/ms5-release-automation.md) and
[coverage gaps](UNTESTED_CODE.md). The hosted website uses GKE: API, worker, Chroma,
RAG and ERE in namespace `antagonist`, with active reranking. Cloud Run remains
the image/configuration source read by the GKE Pulumi stack.

Coverage measures exercised code. The existing model gate uses development data;
it is neither held-out semantic acceptance nor a comparison with the deployed
incumbent. ERE remains statistical context, not causal evidence. The finished
MS3 audit and its original target are preserved.
