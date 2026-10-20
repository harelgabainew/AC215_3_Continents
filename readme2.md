# The Antagonist

Check economic claims against official FRED data. Submit a claim, review the
evidence, and see the calculation behind the verdict. Built for Harvard AC215.

## Architecture

```mermaid
flowchart LR
    WEB["Web app"] --> API["Claim analysis<br/>and verification"]
    API <--> RAG["Series search"]
    RAG <--> CHROMA[("Chroma")]
    INGEST["Metadata setup"] --> CHROMA
    API <--> FRED["FRED data"]
```

Search finds relevant series descriptions stored in Chroma. The analysis API
fetches the required FRED values, checks the numbers, and returns the result.

AI agents, sign-in, streaming responses, and cloud hosting are planned additions.

## Project Structure

```text
.
├── compose.yaml          # Local services
├── .env.example          # Environment template
├── apps/web/             # Web interface
├── services/
│   ├── api/              # Claim analysis and verification
│   ├── rag_api/          # Metadata setup and search
│   └── agents/           # Planned agents
├── packages/contracts/   # Shared data definitions
├── ml/                   # Interpretation rules and model tools
├── configs/              # FRED catalog and settings
├── tests/                # Backend tests
├── experiments/          # Research and model training
├── artifacts/            # Local model files
├── infra/                # Operations guides
└── docs/                 # Architecture and milestone evidence
```

Python services use uv with locked dependencies. The frontend uses npm.

## Quick Start

You need Docker Desktop running with Linux containers and Compose v2,
internet access, and a FRED API key. Run commands from the repository root.

For a new checkout, copy the environment template. Keep an existing `.env`.

```powershell
Copy-Item .env.example .env
```

Set `FRED_API_KEY` in `.env`. No LLM API key is required.

To enable the trained reranker, follow the [model setup guide](docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).
The app can run without these weights using ordinary search.

```powershell
docker compose up --build -d
docker compose ps -a
```

The first start downloads the search model and builds the index. Wait for
`ingest` to exit with code 0 and `chroma`, `rag_api`, `api`, and `web` to become
healthy. Later starts reuse the saved index.

| Service | Address |
|---|---|
| Web app | http://127.0.0.1:5175 |
| Analysis API | http://127.0.0.1:8002/docs |
| Search API | http://127.0.0.1:8001/docs |
| Chroma | Internal only |
| Ingestion | Setup job; no web address |

Check that live analysis is ready:

```powershell
Invoke-RestMethod http://127.0.0.1:8002/api/v1/ready
```

Expect `ready: true`. Open the web app and choose **Single claim** or
**Load example**. Discussion and Screenshot are demos.

## Configuration

The root `.env` supplies the FRED key and optional reranker settings.
See [.env.example](.env.example) for defaults. Never commit `.env` or credentials.

Common commands:

```powershell
docker compose logs -f <service>
docker compose down
```

Normal shutdown preserves the index and downloaded model cache.

## Adding a Service

Create its source code, Dockerfile, dependency files, and README. Add it to
`compose.yaml` if it should run locally, then add relevant tests and documentation.

See the [startup guide](infra/runbooks/startup.md), [test guide](tests/README.md),
and [documentation index](docs/README.md) for more detail.
