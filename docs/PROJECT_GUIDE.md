# The Antagonist

<a id="idea"></a>
## What the application answers

A reader may want to check both a number and the conclusion a speaker draws from it. The Antagonist keeps those questions separate. It can also compare how several people use the same evidence.

<a id="philosophy"></a>
<a id="journey"></a>
## Follow a claim from text to result

Consider an illustrative statement, “Prices rose 3.8% over the past year, so unemployment will rise.”

1. **Read the input.** Jev identifies the historical statement and the prediction. A dated comparison needs a price index, location and observation window. A bare headline can leave some of these ambiguous.
2. **Find the measure.** The retrieval service ranks indicator descriptions. The verifier checks the interpretation against the requested measure, units and period. If the evidence cannot resolve the request, the result records the gap.
3. **Check the number.** For an eligible year-over-year comparison, the verifier retrieves both observations from FRED and computes the percentage change. The receipt shows the values behind the result.
4. **Interpret the conclusion.** A verified price change does not establish a future unemployment rate. Eligible historical relationships can receive statistical context. The prediction remains distinct from the historical fact.
5. **Review.** Inspect the evidence, answer an eligible clarification once, or leave the unresolved part visible. Reopening a saved job retrieves its recorded results.

This example explains the decision process. For a reproducible run, follow the [bundled example](../demo/offline/README.md). For new text, use the [live profile](../infra/runbooks/startup.md).

<a id="agents"></a>
## Compare several speakers

Discussion keeps the original authors, statements and source identifiers. Classification assigns stance and relevance. Individual factual claims pass through the shared verifier. The supporting and opposing cases cite the resulting evidence, and the arbiter weighs both sides. A speaker can support an argument while citing an incorrect statistic. See [the demonstration](engineering/ai-economy-demo-2026-12-12.md) and [role boundaries](architecture/discussion-verification-flow.md).

<a id="architecture"></a>
<a id="layout"></a>
## Where the work happens

| Component | Responsibility |
| --- | --- |
| [Frontend](../apps/web/README.md) | Input, authentication, progress, clarification, evidence and history |
| [API and worker](../services/api/README.md) | Authorization, admission, storage, per-source verification and report jobs |
| [Retrieval](../services/rag_api/README.md) | Catalog search and reranking |
| [Statistical service](../services/ere/README.md) | Eligible historical model fits with explicit limitations |
| [Contracts](../packages/contracts/README.md) | Typed requests, saved results and browser validation |

<a id="data"></a>
<a id="trained-model"></a>
The [data inventory](data-inventory.md) separates the index, live numerical observations, model artifacts and evaluation cases. The [training workspaces](../experiments/README.md) document model publication.

<a id="runtime"></a>
<a id="delivery"></a>
## Verify and operate

Use the [system diagrams](architecture/system-overview.md), [test guide](../tests/README.md) and [release runbook](../infra/runbooks/ms5-release-automation.md) for the operating details. Start a repository review with the [submission evidence](milestones/ms5/README.md).

<a id="team"></a>
<a id="ms2-plan"></a>
<a id="future"></a>
<a id="references"></a>
For assignments, prior plans and historical measurements, use the [team map](team/README.md), [milestone records](milestones/README.md) and [earlier project guide](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/docs/PROJECT_GUIDE.md).
