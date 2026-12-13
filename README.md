# The Antagonist

**Check the numbers in an economic argument and see whether the conclusion follows.**

[Open the app](https://the-antagonist-513806.web.app) · [Run locally](#setup-and-installation) · [See the architecture](docs/architecture/system-overview.md) · [Review the submission](docs/milestones/ms5/README.md)

Suppose someone says that consumer spending fell sharply in April 2020 and **therefore** industrial production fell. Both numbers can be right while the explanation remains unproven. The Antagonist shows the observations behind each statement and examines the relationship separately.

| Choose | Try it with | What to inspect |
| --- | --- | --- |
| **Claim** | One person's argument about spending and industrial production | The economic series, dates, units, calculation and evidence for each statement. Then check what the relationship analysis can establish. |
| **Discussion** | Four fictional speakers debating whether the U.S. should accelerate AI adoption | The supporting and opposing cases on productivity, employment and household costs. Follow citations to the original speakers and inspect the Arbiter's conclusions. |

The [hosted app](https://the-antagonist-513806.web.app/app) uses Google sign-in. Use **History** to reopen recent accepted analyses in the same browser and account. The server checks ownership when a saved result opens.

## Setup and installation

Install Docker with Linux containers and Compose, [uv](https://docs.astral.sh/uv/) and [just](https://just.systems/). From the repository root, run

```sh
just up
```

Open [the local workspace](http://127.0.0.1:5175/app), choose **Claim** or **Discussion**, and load the example. Submit it unchanged. Open a factual result to see its evidence, then return to **History** and reopen the analysis.

This mode runs the web app, API, worker and SQLite storage with [bundled examples](demo/offline/README.md). It recomputes the Claim checks from recorded observations. Unrecognized inputs receive an abstention. No provider keys, cloud credentials or model downloads are needed. The first build requires network access for dependencies. With images cached, set `ANTAGONIST_BUILD=false` to skip the build.

```sh
just status
just smoke
just teardown
```

Teardown stops the local stack and retains saved analyses in named volumes.

### Live providers

To check a new headline or discussion, use the hosted app or follow [live setup](infra/runbooks/startup.md). Local live mode requires FRED and Jev keys, an authorized Vertex AI project, Application Default Credentials and the released reranker files. It reports unavailable providers explicitly.

```sh
just up-live
just status live
just logs live
just teardown live
```

## Architecture

1. **Interpret the text.** Jev identifies statements and attributes them to speakers. When confidence is too low, the system can request clarification or abstain.
2. **Find the measure.** Retrieval and a trained reranker rank candidate economic indicators. The verifier checks the series, units, dates and requested operation.
3. **Check the facts.** The API retrieves observations from Federal Reserve Economic Data (FRED) and computes each eligible result independently. The calculation remains available if a later step fails.
4. **Examine the relationship.** When the necessary facts pass, the Economic Relationship Engine (ERE) can add statistical context. A fit to historical data cannot establish causation.
5. **Explain the evidence.** Claim produces an assessment. Discussion builds supporting and opposing cases from the same evidence, then the Arbiter identifies agreements and unresolved questions.

Firebase hosts the web app and handles sign-in. A Google Kubernetes Engine (GKE) gateway routes requests to FastAPI and worker services. Cloud Tasks schedules work, Firestore stores job state and results, and Chroma indexes indicator metadata.

[Deployment and sequence diagrams](docs/architecture/system-overview.md) · [Claim walkthrough](docs/PROJECT_GUIDE.md) · [Discussion flow](docs/architecture/discussion-verification-flow.md) · [Confidence and access controls](docs/engineering/ms4-review-safeguards.md)

## Testing and evaluation

| Command | Checks |
| --- | --- |
| `just test` | Six backend test groups and frontend quality checks |
| `just test-e2e` | Browser workflows, visual checks and isolated browser-to-API integration |
| `just check-all` | Lint, test registration, live Compose configuration, `just test` and mocked Pulumi tests |
| `just test-training` and `just test-training-pipeline` | Frozen training recipe and Vertex training and publication pipeline |
| `just coverage` | Combined API, RAG and ERE backend coverage against a 70% minimum |
| `python scripts/check_data_integrity.py` | Registered data, fixtures, evidence and DVC pointer checks |

The [test guide](tests/README.md) distinguishes isolated checks from [opt-in live tests](tests/e2e/README.md). For model quality, see the [retraining and promotion policy](experiments/pam/reranker-vertex-ai/RETRAINING.md), [evaluation records](docs/research/README.md) and [dataset limitations](golden_dataset/README.md). Code coverage measures execution of software, not accuracy on new claims.

## Deployment

Every pull request runs browser-to-API integration. Changes on `main` trigger a GKE application rollout after CI and the applicable image releases succeed. Cluster foundation changes are managed separately. For manual recovery, `just deploy` dispatches the workflow for remote `main` through the authenticated GitHub CLI.

[CI workflows](.github/workflows/) · [Deployment and rollback](infra/runbooks/ms5-release-automation.md) · [Monitoring and incident response](infra/runbooks/gke-alerts.md) · [Replica scaling, measured latency and estimated GKE costs](docs/milestones/ms5/evidence/release-2026-12-13/README.md)

## Known issues and limitations

- **Offline mode** recognizes the bundled examples and needs network access for the first build. Use the hosted app or `just up-live` for new inputs.
- **Incomplete evidence** can leave a claim unresolved. A Discussion can return all three reports with a [partial result](docs/milestones/ms5/evidence/release-2026-12-12/README.md) when a factual check still needs clarification.
- **Statistical context** describes historical relationships. It cannot establish that one change caused another. Jev's confidence controls routing and does not measure factual truth.
- **Model evaluation** uses development queries to validate reranker improvements. Accuracy on independent, unseen claims remains unverified.
- **Availability** can briefly drop during deployment or [replica scale-down](docs/milestones/ms5/evidence/release-2026-12-13/scaling.md#health-checks-and-recovery). If a request is interrupted, check History for a saved result before resubmitting.

## Repository structure

| Area | Start here |
| --- | --- |
| Application | [Web](apps/web/README.md), [API and workers](services/api/README.md), [shared contracts](packages/contracts/README.md) |
| Evidence and models | [Retrieval](services/rag_api/README.md), [ERE](services/ere/README.md), [ML](ml/README.md), [configuration](configs/README.md) |
| Reproduction | [Offline examples](demo/offline/README.md), [data and recovery](data/README.md), [training workspaces](experiments/README.md) |
| Engineering | [Infrastructure](infra/README.md), [scripts](scripts/README.md), [contributing](CONTRIBUTING.md) |
| Project records | [Documentation](docs/README.md), [submission evidence](docs/milestones/ms5/README.md), [milestone deliverables](docs/milestones/README.md), [team](docs/team/README.md), [archive](archive/README.md) |
