# Martin's ERE integration — implementation and review handoff

**November 12 current-use note:** the [November 11 cloud evidence](evidence/cloud-deploy-2026-11-11/README.md)
records a Vertex ERE bundle run, GCS publication and Cloud Run ERE bundle loading,
plus Firebase sign-in/Hosting and a factual API request. It does not record an
end-to-end cloud ERE diagnostic, independent recovery of the original local
snapshot/bundle, or Martin's method acceptance. The original November 6 review
request, local artifact identities, reproduction commands and measurements below
remain unchanged; a newly generated cloud bundle must not be substituted as an
exact-byte copy of the original run.

**Prepared for Martin · November 6, 2026 · review pending.** Harel
requested this handoff after the local integration checks. Your
[notebook](../../../experiments/martin/predictor_selection_design.ipynb) and
[FRED helper](../../../experiments/martin/helpers.py) at source commit
`6ae860e126fc0d278be5be0d76c2adbb6c171512` were preserved. Production imports no
experiment code. This document does not record your approval, reopen an audit,
or establish cloud deployment or milestone completion.

The current pilot is connected from a user's argument through factual checks,
the ERE service and the evidence UI. It returns your method's **frozen in-sample
predictor-selection diagnostic**. It does not yet produce forecasts, evaluate
held-out predictive improvement, estimate uncertainty, or decide whether an
asserted causal explanation is true. The profile remains
`experimental_not_released`; integration status and scientific release approval
are separate.

## 1. What we preserved from your method

The [versioned pilot configuration](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/configs/ere_pilot.yaml) fixes
`martin-monthly-cpi-unrate-diagnostic-v1` to January 2000–September 2025, with these
seven monthly series in canonical order:

| Variable | FRED series | Role | Transformation in the recorded run |
| --- | --- | --- | --- |
| `unemployment` | `UNRATE` | Target | Level |
| `cpi` | `CPIAUCSL` | Claim predictor | Monthly percentage change |
| `industrial_production` | `INDPRO` | Control | Monthly percentage change |
| `policy_rate` | `FEDFUNDS` | Control | Level |
| `retail_sales` | `RSAFS` | Control | Monthly percentage change |
| `business_loans` | `BUSLOANS` | Control | Monthly percentage change |
| `oil_price` | `MCOILWTICO` | Control | Level |

The packaged method retains these steps:

1. Run ADF on each level series, with a constant, AIC autolag and threshold 0.05.
   If its p-value is at least 0.05, transform once using
   `100 * values.pct_change(fill_method=None)`, then rerun ADF. A series still
   flagged at the threshold stops the run for review.
2. Construct lag blocks up to six months. Fit candidate lag orders 1–6 on the
   **same sample**, including the six-month warmup for every candidate. Select
   the lowest BIC; an exact tie selects fewer lags.
3. Keep the target's own lag block. Try removing each remaining predictor's
   entire lag block, accept the best removal only if BIC strictly decreases,
   and repeat. Ties between removals follow the declared variable order.
4. Record the chosen lags, full selection history, retained variables,
   coefficients, ordered features and sample. The model is a single-equation
   dynamic regression with target lags, not a full multivariate VAR.

The recorded run selected **three lags**. It removed CPI, oil price and retail
sales, retaining industrial production, policy rate and business loans.
Its BIC sequence was:

| Step | BIC | Observations |
| --- | --- | --- |
| Full candidate model | 505.47714581931115 | 302 |
| Remove CPI | 489.25831184128856 | 302 |
| Remove oil price | 473.0737320708672 | 302 |
| Remove retail sales | 470.45021472689757 | 302 |

See the complete [selection report](evidence/ere-stage1-2026-11-06/selection-report.json)
for ADF values, candidate lag scores, coefficients and diagnostics. Predictor
removal describes selection within this model and sample; it is not a factual
refutation or proof that an economic effect does not exist.

## 2. What changed when packaging the notebook

| Area | Implemented change and reason | Review source |
| --- | --- | --- |
| History acquisition | Preserve raw FRED response bytes, original decimal strings, acquisition times, an explicit common vintage, request bounds and SHA256 hashes. Reject incomplete/paginated, malformed or inconsistent responses; bound response size and waiting; sanitize provider failures. | [history.py](../../../ml/src/antagonist_ml/ere/history.py) |
| Monthly calendar | Require ordered, unique month-start dates and every interior month before constructing lags. Reject missing values instead of letting `dropna()` compress calendar gaps. Remove only the known leading transformation and lag warmup rows. | [features.py](../../../ml/src/antagonist_ml/ere/features.py) |
| Transformation eligibility | Reject non-finite or constant series, invalid ADF outcomes, and nonpositive percentage-change denominators. Attempt only the notebook's one permitted transformation. No interpolation, quarterly aggregation or stock/flow aggregation was added. | [features.py](../../../ml/src/antagonist_ml/ere/features.py) |
| Regression validity | Require at least 60 original observations, at least 10 residual degrees of freedom for candidate designs, full matrix rank, and finite coefficients/BIC. Preserve common samples, target lags and whole-block removal. | [selection.py](../../../ml/src/antagonist_ml/ere/selection.py) |
| Reproducibility | Validate the exact experimental profile; canonicalize feature order; bind snapshot, source, dependency-lock and output hashes. Write a new directory with its manifest last; refuse overwrites. | [runner.py](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/ml/src/antagonist_ml/ere/runner.py) |
| Environment | Use a separate Python 3.13 scientific extra with locked NumPy, pandas, SciPy and statsmodels dependencies. The normal API and ERE serving runtime do not install that extra. | [ML environment](../../../ml/pyproject.toml), [lock](../../../ml/uv.lock), [Docker targets](../../../ml/Dockerfile) |
| Serving | Load and validate a frozen report once. Check identities, file paths/hashes, profile/transform consistency, calendar, coefficients, and lag/BIC history. No request fetches histories or fits a model. | [artifacts.py](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/ml/src/antagonist_ml/ere/artifacts.py), [ERE application](../../../services/ere/src/antagonist_ere/main.py) |

The runner intentionally accepts only this fixed profile. Changing the YAML to
arbitrary series is not a supported way to add model coverage. A new profile
needs reviewed metric semantics, eligibility, validation and serving support.

### What the reproduction establishes

We acquired a fresh snapshot, then ran the original notebook computation and the
packaged computation offline on **that same snapshot**. Selected lags, retained
variables and removal order matched; maximum coefficient, lag-BIC and
selection-BIC differences were all zero. The final result also matches the
notebook's saved BIC rounded to six decimals. The exact comparison is in
[notebook-parity.json](evidence/ere-stage1-2026-11-06/notebook-parity.json).

Your original complete numerical inputs were not committed, so this is not proof
that we recovered the exact vintage used for the notebook's saved output. The
new snapshot records UTC vintage **2026-11-05**, independently of the November 6
local session date. Revised historical values do not reconstruct what was known
at each historical release. Algorithm parity on common data also does not
establish forecast accuracy, causal validity, or stability under other samples.

## 3. Frozen data and artifact identities

| Item | Recorded value |
| --- | --- |
| Original histories | Seven series × 309 months, January 2000–September 2025; no missing values; 211,992 raw response bytes |
| Common fitted sample | August 2000–September 2025, 302 observations after one transformation and six lag warmup months |
| Snapshot ID | `1622076668a96b251c7782c8c587f5716eff96125ef3396cb898fe0eea2525d9` |
| Selection run ID | `337269060e00f6b9d79b3cd062d17d891c9c10a59d1d851e931ee99bbd5ae22e` |
| Report SHA256 | `5757538a943fbee1b554a6aaa731d3f5ab4bbe0503bdcc1f8dd249d1cb1fc676` |
| Recorded fitting runtime | Python 3.13.5; NumPy 2.5.4, pandas 3.1.1, SciPy 1.18.1, statsmodels 0.15.0, HTTPX 0.28.1 |

The [snapshot manifest](evidence/ere-stage1-2026-11-06/snapshot-manifest.json) and
[run manifest](evidence/ere-stage1-2026-11-06/run-manifest.json) carry the detailed
file hashes and provenance. The serving bundle consists of `manifest.json`,
`profile.json` and `report.json`; raw histories are needed for reproduction,
but not for serving that already fitted report.

**Artifact handoff still required:** the exact history and serving directories
are ignored local artifacts on Harel's machine at
`artifacts/ere/martin-pilot-2026-11-06/{history,selection}/`. Compact evidence is
included in the source changes. Pushing source to GitHub does not publish those
bulk artifacts. They have not been published/restored through GCS/DVC, and a
fresh clone cannot serve this run until the matching bundle is supplied.
Pam's [ERE deployment and data handoff](../../team/PAM.md#ere-deployment-handoff--november-6)
covers separate artifact publication, access and independent recovery. Do not
overwrite the Chroma index pointer or publish the entire `artifacts/` directory.

## 4. How the application now uses the diagnostic

The [argument flow](../../architecture/argument-verification-flow.md) remains one
person's argument, extracted with Jev, with independently verified subclaims.
The new attachment path is:

1. Jev identifies statements and an asserted link. RAG/reranking identifies
   metadata candidates; typed compilation fixes each factual calculation.
2. FRED supplies the required observations. Deterministic verification gives
   each eligible statement its own result. ERE cannot change those results.
3. The factual gate checks the required premise and conclusion. A refuted or
   unresolved fact blocks the ERE call for that link. A single claim with no link
   makes no ERE call. OR, conditional and unsupported structures stay explicit.
4. The [shared mapper](../../../packages/contracts/src/antagonist_contracts/ere_mapping.py)
   examines the actual verified `ClaimSpec.verification_check`, rather than
   guessing a metric from prose, a display field or a retrieval score.
5. The [adapter](../../../services/api/src/antagonist_api/orchestration/ere_adapter.py)
   calls the [bounded client](../../../services/api/src/antagonist_api/ere_client.py).
   The [service](../../../services/ere/README.md) returns the loaded report only
   if profile, metric direction and temporal coverage match.
6. The API attaches the typed request/response to that relationship. Python
   validators and the [browser guard](../../../apps/web/api/ere-contract.ts)
   check references, factual gates, metrics, windows and result invariants before
   the [Statistical context panel](../../../apps/web/features/workspace/ERERelationshipEvidence.tsx)
   renders it.

### Exact coverage of this first profile

| Requirement | Current behavior |
| --- | --- |
| Link structure | One premise → one conclusion, positive asserted inference, `all_of`; joint multi-premise links are not silently split |
| Premise | `CPIAUCSL` only, level readings, `kind: change`, `measure: percent`, two adjacent months |
| Conclusion | `UNRATE` only, level readings, `kind: compare`, two ordered distinct months |
| Additional metric constraints | No alternative series, right-side metric, daily selection, magnitude reinterpretation or non-unit scale; unresolved fields and temporal issues prevent mapping |
| Rises and declines | Both retain the same underlying signed metric; the factual predicate checks direction. A decline is not an ERE metric mismatch |
| Time coverage | The combined claim window must fit inside the report's August 2000–September 2025 fitted sample |
| Ordinary “inflation” | Usually year-over-year CPI in the existing grounder; it does not match monthly CPI growth and is explicitly refused |
| Other catalog series or reverse direction | No applicable pilot profile; no automatic refit, fallback or first-candidate substitution |

The current diagnostic uses its **entire fitted window**, even when the argument
mentions only May–June 2020. It does not estimate an effect for that two-month
period. Its sample includes dates after that claim period; that is disclosed
retrospective context, not a historical forecast or an out-of-sample test.

The pilot mapping initially rejected a real UNRATE decline because its factual
check carried `direction: -1`. The verifier already interpreted `operator: lower`
correctly. We fixed the ERE mapping to accept that same level metric, added
Python/browser regressions and repeated the live check. The compiler and factual
calculations were not changed to force a successful ERE result.

### Service and failure boundaries

The application contract is **0.10.0**; the standalone ERE request/response
contract is **`ere-service-1.0`**. Definitions, JSON exports, generated TypeScript
and browser guards were updated together; API and frontend must deploy together.
See [the contract guide](../../../packages/contracts/README.md).

All links share a ten-second ERE stage budget within the existing 300-second
pipeline deadline. Identical profile/metric/window requests reuse a validated
response within the analysis, with link/statement identities rebound and checked.
The client bounds responses to 256 KiB, follows no redirects, validates the echoed
IDs/metrics/sample, and cancels pending I/O on cancellation or timeout. Service
POST bodies are bounded to 32 KiB with a ten-second body-read limit.

Missing configuration/artifacts, service unavailability, malformed responses,
timeouts and cancellation become explicit ERE outcomes. They preserve completed
factual evidence. A corrupt bundle keeps service liveness available but readiness
false. The optional Compose service exposes no host port, mounts the bundle
read-only, runs without provider credentials, and uses a non-root runtime user.

## 5. One actual end-to-end example

Submitted argument:

> CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.

The [captured live response](evidence/ere-stage3-2026-11-06/live-argument-http.json)
records real Jev, RAG, FRED and ERE calls through the web proxy:

| Step | Recorded outcome |
| --- | --- |
| C1 factual check | CPI 255.802 → 257.042; `100 × (257.042 − 255.802) / 255.802 ≈ 0.48475%`, greater than 0.4%; `SUPPORTED` |
| C2 factual check | UNRATE 13.2 → 11.0; −2.2 percentage points; `SUPPORTED` |
| Link L1 | Both required facts supported; gate `passed` |
| ERE request | Predictor `{CPIAUCSL, monthly_percentage_change}`; target `{UNRATE, level}`; claim window May 1–June 1, 2020; exact pilot profile |
| ERE response | `completed`; run ID above; 302 observations; three lags; `predictor_retained: false` |
| Inference status | `assessment_status: not_assessed`; context-only, in-sample, causation not established, effect direction not assessed, uncertainty not evaluated |

In the UI, both facts remain Supported. The relationship area currently says
**“Relationship: Not assessed”** and separately **“Predictor not retained in this
model.”** The first label refers to the asserted inference, not to whether ERE
ran. The expanded evidence shows both windows, metric definitions, controls,
selection history and provenance. C2's factual evidence remains independently
selectable. Screenshots: [argument/context](evidence/ere-stage3-2026-11-06/live-ere-argument.png)
and [C2 evidence](evidence/ere-stage3-2026-11-06/live-ere-c2.png).

The UI wording could make completed statistical analysis versus unestablished
causation clearer; that is a follow-up product review, not a change to the
scientific result. Perspective generation and synthesis remain unimplemented.

## 6. How to reproduce and inspect it

Run these PowerShell commands from the repository root with Docker Desktop using
Linux containers and `uv` available. Existing Jev/RAG setup and the reranker
artifact are covered by the [root setup](../../../README.md#setup-and-installation).
Keep credentials in the ignored `.env`; do not share them in review comments.

### Reproduce the offline selection

First obtain the exact `history` directory from Harel. Then replay into a fresh
directory; this command checks snapshot integrity and does not access FRED:

```powershell
uv run --link-mode copy --project ml --extra ere --locked --isolated python -m antagonist_ml.ere.runner select --config configs/ere_pilot.yaml --snapshot artifacts/ere/martin-pilot-2026-11-06/history --output artifacts/ere/martin-review/selection
```

Compare numerical selection results with the linked report and parity record.
A replay using newer source files or a different Python patch version has its
own provenance and may have a different run ID. Do not rename it to the recorded
ID; exact content identity requires the recorded inputs, source and environment.
The package also gained serving code after the original run, and a source
attribution comment was corrected before publication; neither changes the
selection arithmetic, but source-byte hashes must reflect those changes. The
original run manifests remain unchanged rather than being relabeled as a new run.

For a **new acquisition**, use a different directory and your backend FRED key:

```powershell
uv run --link-mode copy --project ml --extra ere --locked --isolated --env-file .env python -m antagonist_ml.ere.runner snapshot --config configs/ere_pilot.yaml --output artifacts/ere/martin-new-data/history
uv run --link-mode copy --project ml --extra ere --locked --isolated python -m antagonist_ml.ere.runner select --config configs/ere_pilot.yaml --snapshot artifacts/ere/martin-new-data/history --output artifacts/ere/martin-new-data/selection
```

This is a new vintage/run and can differ after FRED revisions. Both commands
refuse to overwrite an existing output directory. The isolated copy installation
avoids the OneDrive lock/hardlink problem observed in the older local environment.

### Run the application with the existing report

Obtain the exact `selection` directory, then set these non-secret lines in `.env`
alongside the existing backend `JEV_API_KEY` and `FRED_API_KEY`:

```dotenv
ERE_BUNDLE_PATH=./artifacts/ere/martin-pilot-2026-11-06/selection
ERE_API_URL=http://ere:8003
```

```powershell
docker compose --profile ere up --build -d
docker compose --profile ere ps
docker compose exec ere python -c "import json,urllib.request; print(json.load(urllib.request.urlopen('http://127.0.0.1:8003/api/v1/ready')))"
python scripts/smoke_argument_ere.py
```

Open **http://localhost:5175/** and paste the argument above. The ordinary
inflation/unemployment example remains useful for testing blocked factual gates;
it is not the compatible ERE example. A blank `ERE_API_URL` disables attachment
without disabling factual checks. Restart the ERE service when replacing the
bundle so the new files are validated and loaded.

For a report-service-only check without Jev/FRED, use the loopback launch and
`smoke_ere.py` instructions in [the ERE README](../../../services/ere/README.md#verification).
GitHub source publication, the local website and the shared Sites website are
separate operations; the ERE integration record does not establish a hosted-site
republication or a cloud endpoint.

## 7. What was tested

These are previously executed checks from the linked evidence, not tests rerun
merely by writing this handoff. Totals overlap and must not be summed as unique
tests. Scientific/container evidence appears in [stage 1](evidence/ere-stage1-2026-11-06/README.md)
and [stage 2](evidence/ere-stage2-2026-11-06/README.md); application evidence is in
[stage 3](evidence/ere-stage3-2026-11-06/README.md).

| Validation | Recorded result | What it establishes |
| --- | --- | --- |
| Scientific Docker tests, network disabled | 43 passed | Calendars, transforms, common-sample selection, acquisition/snapshot bounds, immutable replay |
| Full API Docker tests, network disabled | 3,664 passed | Contracts, mapping/gates, failure isolation, numerical and golden regressions, application integration |
| ERE service Docker tests, network disabled | 67 passed | Artifact integrity, service contract, bounded client, timeout/cancellation and refusal behavior |
| Frontend Docker check | 83 Node tests plus schema/format/lint/types/build passed | Consumer contracts, neutral evidence UI and application build |
| Desktop/mobile browser workflows | 20 passed; four intentional live-provider skips | Evidence details, C1/C2 isolation, edit/cancel, failure states and unchanged visual baselines |
| Isolated browser → Nginx → API → ERE | Six passed | Actual service HTTP wiring with synthetic external sources and artifact |
| Explicit real ERE browser check | One desktop case passed, without mocks | Jev/RAG/FRED facts, ERE report attachment and current browser rendering together |
| Existing live argument smoke | One-, two- and three-claim cases passed | Earlier workflows still function through the web proxy |

Selected live examples do not measure general extraction accuracy or future
prediction quality. The scientific tests do not establish all-series eligibility.
No independent teammate reproduction, held-out forecasting, calibrated intervals,
cloud execution, remote artifact restore or scientific release approval is
claimed. The existing Starlette/httpx test deprecation warning remains.

Reproduction commands for these suites are in [the test guide](../../../tests/README.md)
and the [stage 3 record](evidence/ere-stage3-2026-11-06/README.md#recorded-checks).

## 8. Review order and questions for Martin

Start with [selection.py](../../../ml/src/antagonist_ml/ere/selection.py),
[features.py](../../../ml/src/antagonist_ml/ere/features.py) and the
[parity record](evidence/ere-stage1-2026-11-06/notebook-parity.json), then inspect
[the semantic mapper](../../../packages/contracts/src/antagonist_contracts/ere_mapping.py),
[the service result](../../../services/ere/src/antagonist_ere/main.py) and the
[live response](evidence/ere-stage3-2026-11-06/live-argument-http.json).
The [integration plan](ERE_INTEGRATION_PLAN.md) describes the remaining work;
proposed evaluation and forecasting modules there are not implemented endpoints.

| Review question | Decision or evidence needed |
| --- | --- |
| Does the packaged calculation preserve your intended method? | Check ADF settings, common six-lag warmup, target-lag retention, block-removal logic, intercept and tie behavior against the notebook. Identify any intended change explicitly. |
| Are the data and regression rejection rules appropriate? | Review positive denominator policy, gaps/missingness, 60-month minimum, residual degrees of freedom and singular-design handling before widening coverage. |
| Is this fixed-window report appropriate contextual evidence for shorter claims? | Confirm or revise the retrospective coverage rule, including dates after the claim period, without presenting it as a period-specific causal test. |
| Which semantic profile comes next? | Decide whether to add a separately fitted year-over-year inflation profile and how to validate it. Do not relabel monthly CPI growth as YoY inflation. |
| How should additional series and controls be selected? | Define reviewed target/predictor directions, control policy, data eligibility and profile release criteria. The 1,000-series metadata index is not 1,000 validated ERE models. |
| What should “predictor not retained” communicate? | Review the current wording and the distinction between completed selection, factual support and unestablished causation. Any replacement text must preserve those limits. |
| How do we add evaluated predictive information and uncertainty? | Specify chronological splits/origins, baseline/full/reduced models, leakage rules, loss metrics and calibration before implementing the remaining forecasting plan. |
| What can Pam deploy and independently restore? | Confirm the exact snapshot/bundle handoff, artifact identities and resource expectations; then record actual cloud runs and recovery evidence separately. |

Record review findings against source paths or item IDs in a new review response
or follow-up decision record. Preserve this implementation evidence and the
original notebook/audit history. A passing test or completed integration does not
resolve these scientific questions or imply team agreement.
