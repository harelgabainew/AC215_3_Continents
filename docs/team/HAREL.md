# Harel — workstream

**November 21 current status:** [MS4 completed work, original-plan gaps and teammate deployment request](../milestones/ms4/documents/STATUS_MS4.md).
Discussion Live is published with passing CI; ERE research, independent evaluation,
production monitoring, cloud validation and submission work remain partial/open.
This does not change existing team assignments or the finished MS3 audit.

**Current workstream · reconciled November 12, 2026.** See the [team allocation](README.md)
and [MS3 task board](../PROJECT_TRACKER.md#task-board).

Harel and Martin share argument extraction, verification integration, ERE research,
data/model/evaluation, contracts, explanation, frontend and application tests. Pam
owns cloud execution/deployment. Name a lead/reviewer per task and hand over locked
entrypoints, artifact contracts, validation and resource expectations.

Harel is the sole MS3 plan audit reviewer. His
[audit is Finished](../milestones/ms3/audit/audit-harel.md), and its original
observations and corrections remain the source for the requested
[November 4 draft](../milestones/ms3/PLAN_ms3_v2.md). No Martin/Pam audit or team
discussion is a prerequisite. Implementation reviews and engineering decision
gates remain separate; the completed plan audit does not establish team agreement.

Pam's [November 11 cloud record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
now supplies deployed services, Firebase sign-in/Hosting, a live factual API
result, correlated logs and a successful Vertex ERE bundle pipeline. Cloud MiniLM
is off. Shared follow-up remains independent semantic acceptance, broader ERE
profiles, held-out evaluation/uncertainty and generated explanation; cloud
training/operational gaps remain explicit in that record.

## Individual Q&A: Pulumi, Docker and uv

For model-quality questions, use the [Jev, reranker and ERE evaluation/monitoring
map](MODEL_EVALUATION_MONITORING.md): reference data, scoring code, recorded
measurements, runtime events, tests and limitations.

Use the [file-by-file preparation guide](PULUMI_QA_PREPARATION.md) for exact file
locations, an API deployment walkthrough, Docker/uv connections, ERE bundle
production versus promotion, and likely questions with grounded answers.

## Local Docker demonstration: step by step

**Demo instructions added November 19, 2026.** These are startup and verification
instructions, not a record of a successful new run. Rehearse before the Q&A:
the first build and index preparation can take several minutes.

### 1. Open Docker Desktop and the repository terminal

Start Docker Desktop and use **Linux containers**. Open PowerShell in the
repository root, where `compose.yaml` is located. Check Docker is available:

```powershell
docker version
docker compose version
```

Docker runs the component environments. You do not need to activate the ML
Python virtual environment to run these commands.

### 2. Check credentials and local artifacts

The existing root `.env` must contain working `FRED_API_KEY` and `JEV_API_KEY`
values. Inspect/edit it privately; do not display credentials during the demo.
Do not overwrite an existing `.env`. Only if it is missing, create it with:

```powershell
Copy-Item .env.example .env
```

Check the reranker and default ERE bundle files without printing their contents:

```powershell
Test-Path artifacts/series-reranker-v1/manifest.json
Test-Path artifacts/series-reranker-v1/model.safetensors
Test-Path artifacts/ere/martin-pilot-2026-11-06/selection/manifest.json
Test-Path artifacts/ere/martin-pilot-2026-11-06/selection/profile.json
Test-Path artifacts/ere/martin-pilot-2026-11-06/selection/report.json
```

Each should return `True`. File existence does not establish model or bundle
validity; readiness checks below verify loading. If files are missing, follow
the [root setup instructions](../../README.md#setup-and-installation) and
[ERE service guide](../../services/ere/README.md).

### 3. Enable local ERE and active reranking

In the same PowerShell terminal:

```powershell
$env:ERE_API_URL = "http://ere:8003"
$env:ERE_BUNDLE_PATH = "./artifacts/ere/martin-pilot-2026-11-06/selection"
$env:RERANKER_MODE = "active"
```

These settings apply to this terminal and take precedence over corresponding
`.env` values. ERE serves the frozen report; it does not train a model at startup.

### 4. Build and start the full local stack

```powershell
docker compose --profile ere up --build -d --wait --wait-timeout 600
```

Compose starts Chroma, runs ingestion, starts RAG, then API and web according to
their dependencies. The `ere` profile also starts the optional report service.
The command waits for container readiness; allow time for initial downloads.

### 5. Show the container status

```powershell
docker compose --profile ere ps -a
```

| Service | Expected status | Role |
|---|---|---|
| `chroma` | Healthy | Metadata vector database |
| `ingest` | Exited (0) | Completed index population |
| `rag_api` | Healthy | Candidate retrieval and reranking |
| `api` | Healthy | Jev orchestration and deterministic verification |
| `web` | Healthy | Frontend and Nginx proxy |
| `ere` | Healthy | Frozen statistical report service |

`ingest` exiting successfully is expected: it is a one-off job, not a persistent
web service. If startup fails, inspect the logs rather than claiming readiness:

```powershell
docker compose --profile ere logs --tail 100 chroma ingest rag_api api web ere
```

See [troubleshooting](../../infra/runbooks/troubleshooting.md). Container health
alone does not prove that live Jev/FRED calls or trained reranking work.

### 6. Open the local app and check readiness

- App: <http://127.0.0.1:5175>
- API documentation: <http://127.0.0.1:8002/docs>
- RAG readiness: <http://127.0.0.1:8001/ready>

On RAG readiness, look for `reranker.mode: active` and `reranker.available: true`.
Missing weights can leave retrieval available without trained reranking.
Chroma and ERE intentionally have no host ports; they communicate inside Docker.

For a full API readiness check, run:

```powershell
Invoke-RestMethod http://127.0.0.1:8002/api/v1/ready | ConvertTo-Json -Depth 10
```

This check can call live providers. A real successful claim submission remains
the demonstration of the user-facing path.

### 7. Watch new local logs while submitting once

Open a second terminal in the repository root and run:

```powershell
docker compose --profile ere logs --follow --tail 0 web api rag_api ere
```

Keep it visible next to the browser. In the **local** app, choose **Single claim**
and submit a new argument. Open DevTools **Network**, select `analyze`, and show
its payload, response headers, JSON response and corresponding UI evidence.
Match `X-Request-ID` to structured `correlation_id` logs where present.
Nginx access logs do not necessarily carry that correlation ID.

This command follows local containers. `python scripts/trace_analysis.py --live`
watches the deployed cloud services and is not the local Docker log command.

### 8. Demonstrate factual gates and optional ERE

Try the historically successful local example:

> CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.

Show the actual fresh response and check:

1. Jev extracts both statements and their asserted relationship.
2. Each statement has its own selected series, observations, calculation and verdict.
3. Both required factual checks pass before the relationship gate can pass.
4. `ere_status: completed` and a populated ERE response demonstrate report retrieval.
5. The UI shows statistical context separately from factual verdicts.

Do not assume this input succeeds on every run. Explain any returned blocked,
unsupported or unavailable status. Ordinary year-over-year inflation does not
match the initial monthly CPI-growth ERE profile. A passed gate or completed ERE
report does not prove causation or the validity of the asserted inference.

### 9. What to say to the TA

> Docker Compose runs our frontend, API, retrieval service, Chroma database and
> ERE report service locally. The browser talks to Nginx, which forwards API
> requests to FastAPI over the Docker network. The API uses RAG to retrieve
> candidate series, Jev to interpret the argument, and deterministic code to
> check the claim against FRED observations. Eligible passed factual gates can
> receive a frozen ERE report. Jev inference and FRED data access still use
> external providers, so local deployment does not mean offline execution.

### 10. Stop the demonstration

Press **Ctrl+C** in the log-following terminal to stop displaying logs. This
does not stop containers. To shut down the entire local stack:

```powershell
docker compose --profile ere down
```

Named volumes retain the Chroma index and model cache. Do not add `--volumes`
when you want to preserve them. For another run from a new terminal, repeat the
environment settings in step 3 before the startup command.

## November 6 ERE integration handoff

The monthly CPI-growth → unemployment-level pilot is connected to passed factual
gates and a separate statistical-context panel on contract 0.10.0. The
[implementation record](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
separates offline, browser and real-provider validation. Harel requested the
documentation update, [Martin's detailed review](../milestones/ms3/ERE_MARTIN_REVIEW.md)
and publication to main. This does not imply Martin's approval, cloud deployment
or completed MS3 forecasting. Broader profiles, held-out evaluation, calibrated
uncertainty and shared-host publication remain explicit follow-ups.

The following handoff is preserved as October 18 history. Its contract version and
then-next steps describe that release. Current interfaces and coverage are in the
[contract guide](../../packages/contracts/README.md) and
[verification flow](../architecture/claim-verification-flow.md).

## October 18 model handoff

Removed the logistic selector and verdict tree; integrated MiniLM into active
RAG ordering with an explicit dollar-basis guard and contract v0.7.0 provenance.
The deterministic grounder/verifier remain. Export lives in
`ml/src/antagonist_ml/training/export_reranker.py`; runtime and policy live in
`services/rag_api/reranker.py` and `ranking_policy.py`. No production code imports
experiments. Source-separated tests and limits are in the
[release report](../milestones/ms2/reranker-active.md).

Next: independent human-reviewed retrieval/grounding evaluation, broader safe
wording coverage and Martin/Pam review. Ordering is active; automatic semantic
series selection is not. Unreviewed synonyms formerly handled by the selector
may now abstain. B/C/D remain experimental, and publication does not imply
milestone acceptance.
