# Offline reviewer demonstration

From a fresh checkout, with Docker, uv and just installed:

```powershell
just up
just smoke
just teardown
```

Open http://127.0.0.1:5175/app and choose a bundled example. Set `OFFLINE_PORT`
to use another loopback port. No environment file or provider credentials are
needed. First builds download locked dependencies/base images; this is not an
air-gapped installer. Once images are cached, `ANTAGONIST_BUILD=false` skips builds.

The real API routes, validation, worker scheduling, SQLite persistence and UI run.
The fixture API has an internal Docker network, so it cannot call external
providers. Nginx has a second network only to expose its loopback browser port.
The production API image does not contain `demo/`; only the named `offline`
Docker stage copies these files. Explicit hosted/auth configuration refuses to
start this fixture entry point. The live UI rejects fixture responses.

Only exact source text matches replay cached results. The Claim example also
recomputes numerical verdicts from cached observations. No embeddings, reranker
weights or model inference run: cached retrieval/evidence receipts replace those
dependencies. This is a reproducibility/UI demonstration, not evidence of live
provider availability or new extraction accuracy. Edited/unrecognised input
abstains; provider failure in live mode never switches to fixtures.

The Claim fixture comes from `tests/fixtures/ere-model-analysis.json` (the default
PCE/industrial-production example). The Discussion fixture contains only the
request and result from local provider run
`artifacts/ai-economy-demo-20261212/provider-run-02/cc9290d2587fa6e617e693acd6f07a52.json`.
Its participants are fictional demonstration personas. Recorded dates, evidence
and model context remain dated; runtime responses add a conspicuous fixture
warning and `execution_mode=fixture`. Credentials, job owners and billing ledgers
are not bundled. Both fixtures are versioned here, not fetched from an earlier commit.

The named volume keeps reports across `down`/`up`. This local demo shares one
development identity; it is loopback-only and must not be exposed publicly.
The normal UI history list remains browser/account scoped; cloud job payloads
are stored separately in Firestore. No cross-device history index is implied.

For providers, follow the [live startup guide](../../infra/runbooks/startup.md)
and use `just up-live` / `just teardown live`. `just up` always selects fixtures;
direct script invocation still supports `ANTAGONIST_MODE` for automation.
