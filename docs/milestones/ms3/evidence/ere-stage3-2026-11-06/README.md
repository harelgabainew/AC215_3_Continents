# ERE application and UI integration — November 6, 2026

This record covers local implementation after the [offline reproduction](../ere-stage1-2026-11-06/README.md)
and [internal service](../ere-stage2-2026-11-06/README.md). Work began from local
`main` at `6ae860e126fc0d278be5be0d76c2adbb6c171512`; it is not a cloud deployment,
GitHub publication, teammate acceptance or completed MS3 forecasting evaluation.
Martin's notebook and original observations remain unchanged.

## Implemented behavior

`AnalysisResponse` 0.10.0 embeds typed ERE request/response envelopes in each
relationship. The factual gate runs first. A failed or unresolved prerequisite
prevents the ERE request; unsupported structures stay explicit. Passed gates map
only when both actual verified checks match the pilot: an explicit CPIAUCSL
percentage change between adjacent months and a UNRATE level comparison, each
with a single series. Rises and declines refer to the same signed metric. YoY
inflation, alternative series, multi-premise relationships and unsupported
windows do not acquire a misleading report.

The API attaches context through a bounded internal HTTP client. All links share
a ten-second stage budget within the existing analysis deadline; identical
profile/metric/window requests reuse one validated response with rebound IDs.
Service errors, timeout and cancellation preserve completed factual results.
The service loads a frozen bundle; no request fits a model or changes its window.

The UI shows a separate neutral **Statistical context** panel. Its expandable
evidence identifies predictor/target definitions, claim and fitted windows,
controls, lags, BIC selection history, vintage, run/snapshot/report hashes and
limitations. Predictor retention is not a factual or causal verdict.
`assessment_status` remains `not_assessed`; the result remains in-sample and
context-only, with causation not established and no assessed effect direction or
forecast uncertainty. Individual C1/C2 evidence remains separately selectable.

## Validation scope

The API tests cover exact metrics, references and gates; service failures and
shared budgets; real deterministic calculations with controlled external inputs;
and legacy numerical regressions. The isolated browser stack uses the actual
Nginx/API/ERE HTTP path with synthetic claim sources and a synthetic artifact,
without provider credentials. Browser fixtures establish UI behavior, not model
accuracy. Real-provider observations and their acquisition times are recorded
separately below. No untouched benchmark score or forecast accuracy is claimed.

A live check identified an overly restrictive mapping: the real compiler emitted
`direction: -1` for an unemployment level comparison using `operator: lower`.
Both facts were supported, but the initial mapper refused the profile. The fix
accepts increase/decrease directions as the same metric, with backend/frontend
regressions; `magnitude`, alternative readings and different transformations
remain rejected. This did not change the compiler or factual calculations.

## Recorded checks

| Check | Result and scope |
| --- | --- |
| Full API Docker suite, network disabled | 3,664 passed; includes shared contracts, adapter, full pipeline, numerical/golden regressions |
| Lightweight ERE service Docker suite, network disabled | 67 passed; artifact/service/client contracts and failure handling (overlaps the API suite) |
| Frontend Docker check | Schema drift, format, lint, TypeScript, 83 Node tests and production build passed |
| Desktop/mobile browser workflows | 20 passed, 4 intentional live-provider skips; unchanged existing visual baselines, statistical details, error states, evidence isolation and edit/cancel |
| Isolated browser → Nginx → API → ERE suite | 6 passed with synthetic external sources/artifact; no provider credentials |
| Real browser → Nginx → API → Jev/RAG/FRED → ERE | 1 desktop test passed without mocks; exact factual results and context validated in the browser |
| npm dependency audit | Passed policy check: 5 existing moderate/low advisories, no unexcepted high/critical issues |
| Data registry and documentation | 170 versioned files validated; updated local links and whitespace checks passed |

The Python suites report the existing Starlette/httpx deprecation warning.
Offline browser runs intentionally skip credentialed live-provider tests;
the ERE live case above was run explicitly. Existing one-, two- and three-claim
live proxy checks also passed; their exact responses are in
[live-argument-regression.json](live-argument-regression.json).

The compatible live example was:

> CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.

The [recorded response](live-argument-http.json) contains two `SUPPORTED` results:
CPI 255.802 → 257.042, a 0.48475% change, and unemployment 13.2 → 11.0,
a −2.2 percentage-point change. The factual gate passed. ERE returned the
stage 1 frozen report (302 monthly observations, 3 lags; CPI predictor not retained),
run `337269060e00f6b9d79b3cd062d17d891c9c10a59d1d851e931ee99bbd5ae22e`.
The interpretation remains contextual and noncausal. Live FRED values can be revised.
UTC timestamps in the files are November 5, corresponding to November 6 locally.

[Live argument and statistical context](live-ere-argument.png) ·
[Independent C2 evidence](live-ere-c2.png)

Reproduction commands from the repository root:

```powershell
docker build --target tests -f services/api/Dockerfile -t antagonist-api-ere-tests .
docker run --rm --network none antagonist-api-ere-tests
docker build --target tests -f services/ere/Dockerfile -t antagonist-ere-service-tests .
docker run --rm --network none antagonist-ere-service-tests
docker build --target browser-tests -f apps/web/Dockerfile -t antagonist-browser-ere-tests .
docker run --rm --init --ipc=host antagonist-browser-ere-tests
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml up --build --abort-on-container-exit --exit-code-from browser
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml down --volumes
# Live stack/provider checks, explicitly opt-in:
python scripts/smoke_argument_ere.py
python scripts/smoke_test.py
docker run --rm --init --ipc=host -e LIVE_ERE_SMOKE=1 -e PLAYWRIGHT_BASE_URL=http://host.docker.internal:5175 antagonist-browser-ere-tests npx playwright test tests/e2e/ere-live.spec.mjs --project desktop --workers 1
```

## Operation and remaining work

Set API `ERE_API_URL=http://ere:8003` and start the `ere` Compose profile with the
verified selection bundle. Leave the URL blank to disable attachment while
keeping factual verification. The ERE service exposes no host port and receives
no provider keys. API and frontend must deploy together on 0.10.0.
See the [service guide](../../../../../services/ere/README.md) and
[startup runbook](../../../../../infra/runbooks/startup.md).

The pilot's monthly CPI-growth → UNRATE coverage is deliberately narrow. A
compatible YoY profile, broader validated coverage, chronological held-out
forecast comparison, calibrated uncertainty, tracked cloud training/deployment,
artifact publication/recovery and independent review remain unfinished.
The [Pam handoff](../../../../team/PAM.md#ere-deployment-handoff--november-6)
records cloud obligations without asserting her acceptance or execution.
The shared Sites publication is separate from this local integration.
