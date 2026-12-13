# References and source authority

Use the [submission guide](../milestones/ms5/README.md) to match current engineering requirements to the evidence. Earlier reviews used the source versions available at the time. Recheck provider instructions before changing a deployment.

## Course and supplied feedback

| Source | Use and limit |
|---|---|
| [Official MS5 brief](https://harvard-iacs.github.io/2026-AC215/milestone5/) | Final deliverables and evaluation criteria |
| [MS4 design and review](../milestones/ms4/README.md) | Submission materials and the original design decisions |
| [Official MS3 brief](https://harvard-iacs.github.io/2026-AC215/milestone3/) | Training, workflow, serving, monitoring and API obligations; deadline November 12, 10 PM ET. Product/model choices are the team's design. |
| [Official MS2 brief](https://harvard-iacs.github.io/2026-AC215/milestone2/) | Historical milestone context; original requirement checks retain their recorded dates. |
| [Javier's supplied technical feedback](../milestones/ms3/audit/audit-harel.md#r1-21) and [API demonstration observation](../milestones/ms3/audit/audit-harel.md#r1-22) | Harel supplied the October 28 email/grading text. The explicit written request is a short note on forecasting's contribution; the broader three-layer implementation goal is Harel's product direction. |

## Argument analysis and empirical methods

| Primary source | Use and limit |
|---|---|
| [Modgil and Prakken, ASPIC+ tutorial](https://research-portal.uu.nl/ws/files/6251168/ASPICtutorial.pdf) | Premises, inference and objection targets inform a bounded application schema; not an economic rulebook or causal-identification method. |
| [TypeSafe primitives](https://docs.typesafe.ai/primitives) | Official typed-judgment interface for evaluating Jev suitability. The suggested jevmodel.org guide is independent and unaffiliated; output shape alone does not establish semantic accuracy. |
| [FRED realtime periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) | Revised-data versus historical-information-set semantics. |
| [FRED observations API](https://fred.stlouisfed.org/docs/api/fred/series_observations.html) | Observation acquisition, parameters and provider metadata; actual client behavior is in the repository. |
| [XGBoost quantile example](https://xgboost.readthedocs.io/en/release_3.2.0/python/examples/quantile_regression.html) | Candidate interval method, not a selected ERE family or a time-series split recipe. |
| [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) | Chronological split mechanics; horizon, release and label availability still require task-specific checks. |

## Operational documentation

| Source | Repository authority |
|---|---|
| [Cloud Run container contract](https://docs.cloud.google.com/run/docs/container-contract) and [Vertex pipeline guide](https://cloud.google.com/vertex-ai/docs/pipelines/build-pipeline) | Cloud stacks and ERE bundle pipeline are implemented; [November 11 evidence](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md) records execution. Repository locks/configuration and stack guides determine commands; forecasting evaluation and tracked MiniLM training remain open. |
| [Chroma](https://docs.trychroma.com/), [Docker Compose](https://docs.docker.com/compose/), [uv](https://docs.astral.sh/uv/) | General tool references. Existing configuration, locks and the maintained runbooks determine this project's current commands. |
| [FRED API keys](https://fred.stlouisfed.org/docs/api/api_key.html) and [terms](https://fred.stlouisfed.org/docs/api/terms_of_use.html) | Credential/provider-use references; no secret belongs in Git or browser bundles. |

The older F1–F4/T1–T3/C1 shorthand belongs to historical source lists. Prefer direct,
descriptive links in maintained documents. Store quotations and evidence with their
source/date, and distinguish verified facts, design judgments and unresolved questions.
