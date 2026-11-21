# Pulumi, Docker and uv: individual Q&A preparation

Prepared November 19, 2026 from repository source. This is a code walkthrough,
not a new deployment or verification of the current cloud configuration.
Line numbers below are navigation aids for this source version.

## 1. Find the files quickly

In VS Code press **Ctrl+P**, paste a path, then press Enter. Add `:100` to jump
to a line. Start with `services/api/pulumi/index.js`.

| Project folder | Responsibility | Main files |
|---|---|---|
| `services/api/pulumi/` | API image, secrets, identity, private-service permissions, Cloud Run | `index.js` |
| `services/rag_api/pulumi/` | Private RAG Cloud Run service; uses the data stack's image and network | `index.js` |
| `services/data/pulumi/` | Network, private Chroma VM and disk, ingestion job/image | `index.js`, `network.js`, `chroma.js`, `ingest.js` |
| `services/ere/pulumi/` | ERE bundle-production infrastructure and optional report-serving deployment | `index.js`, `pipeline.js`, `service.js` |
| `services/auth/pulumi/` | Firebase authentication setup and configuration exports | `index.js` |
| `apps/pulumi/` | Build and release the static frontend to Firebase Hosting | `index.js`, `deploy-hosting.mjs` |

Each folder has its own `README.md`, `Pulumi.yaml`, stack settings, `package.json`
and `package-lock.json`. The infrastructure programs are **JavaScript**, not Python.

## 2. Your opening answer: how the files connect

> Our Python dependency requirements are in pyproject.toml, and uv.lock records
> the resolved dependency versions and package artifacts. The Dockerfile uses
> uv to install that environment and packages our code into an image. Compose
> runs the containers together locally. Pulumi defines the cloud infrastructure,
> builds and publishes the relevant images, and configures services, identities,
> secrets and connections in Google Cloud.

```mermaid
flowchart LR
    P[pyproject.toml: requirements] --> U[uv.lock: resolved dependencies]
    U --> D[Dockerfile: uv sync and application image]
    D --> C[Compose: local containers]
    D --> B[Pulumi docker-build resource]
    B --> A[Artifact Registry image digest]
    A --> R[Cloud Run service revision]
    I[Pulumi config, IAM and secret references] --> R
```

This diagram describes the API. The hosted frontend is a static Firebase Hosting
release, not the local Nginx container. Chroma runs on a cloud VM, not Cloud Run.

## 3. Understand the Pulumi folder before opening the big file

Use the API folder as the concrete example:

- [Pulumi.yaml](../../services/api/pulumi/Pulumi.yaml): project name
  `antagonist-api`, Node.js runtime and npm package manager. This tells Pulumi how
  to execute the infrastructure program.
- `Pulumi.dev.yaml`: settings for the `dev` stack, such as project/region and
  references to other stacks. A stack is a separately configured instance of a
  Pulumi project. Settings are not the complete infrastructure state.
- [package.json](../../services/api/pulumi/package.json): entrypoint `index.js`
  and JavaScript dependencies: Pulumi core, Google Cloud provider and Docker build
  provider. `package-lock.json` locks this tool environment; `npm ci` installs it.
- [index.js](../../services/api/pulumi/index.js): the actual resource definitions.
- `README.md`: prerequisites and operational commands.

Pulumi state tracks managed resource identities and outputs in the configured
backend. Do not assume the state backend from the presence of `Pulumi.dev.yaml`.
The Google project and the Pulumi project are different concepts.

## 4. Walk through the API Pulumi program from top to bottom

Open [services/api/pulumi/index.js](../../services/api/pulumi/index.js).

### Lines 8-72: imports and configuration

> We load Pulumi, the GCP provider and Docker build provider. We then read project,
> region, service settings and dependencies from stack configuration.

`require` means a setting must exist. `get` allows absence and the code often
supplies a default. `requireSecret` marks provider credentials as secret outputs.
`ragStack` and `ragApiUrl` are mutually exclusive: the code rejects both present
or both absent. Optional `ereStack` enables the ERE connection.

Defaults here include API port 8000 later in the file, 1 CPU, 1 GiB memory,
0-3 instances, and a 330-second request timeout. These are code defaults, not
proof of current deployment settings.

### Lines 74-82: enable required Google APIs

The program declares Cloud Run, Artifact Registry and Secret Manager API services.
`disableOnDestroy: false` leaves these project-wide APIs enabled if this resource
is removed. It does not protect every deployed application resource from deletion.

### Lines 84-118: build, push and identify the container

> We create an Artifact Registry Docker repository, build the API Dockerfile's
> runtime target from the repository root for Linux amd64, and push the image.
> The deployed reference uses the image digest so it identifies exact image content.

Why root build context? The Dockerfile copies shared `packages/contracts`, `ml`
and `configs`, not only `services/api`.

Why `target: runtime`? The file also contains a `tests` stage, which should not be
the production application command. `push: true` publishes the built image.
Although the build tags `latest`, `imageRef` uses `@${image.digest}` for deployment.
Digest pinning identifies the produced image; it does not itself record the Git
commit or make every future rebuild byte-for-byte identical.

`pulumi.interpolate` builds a string containing values that may only become
available after resources are created. An Output is not an ordinary ready-made
string; Pulumi also uses it to track dependencies and secret propagation.

### Lines 120-160: service identity and provider secrets

> The API gets a dedicated runtime service account. FRED and Jev keys are stored
> in Secret Manager. We grant that account access to the specific secrets and
> inject secret references into the container at runtime.

`providerSecret` creates the secret, a secret version, an access grant and the
environment-variable reference. The version is pinned, so a new configured key
version changes the service template. Keys are not Docker build arguments or
frontend settings. Pulumi secret handling does not mean credentials can never be
accessed by authorized operators; do not display them in a demo.

### Lines 162-206: connect ERE and RAG

`StackReference` reads exported outputs from another deployed stack. It does not
deploy that stack automatically.

For ERE, the code reads its URL/project/region/service name, grants the API runtime
account `roles/run.invoker`, and sets `ERE_API_URL` plus
`ERE_AUTH=google-id-token`. RAG follows the same pattern with `RAG_API_URL` and
`RAG_AUTH`. The runtime clients obtain audience-specific Google ID tokens.

> Knowing a private service URL is insufficient: the caller also needs the
> invocation permission and a valid identity token.

### Lines 208-245: network, Firebase and browser configuration

Optional data-stack configuration adds Direct VPC egress and the Chroma client
network tag. `PRIVATE_RANGES_ONLY` sends private destinations through the VPC;
public provider calls keep the ordinary internet route. The API currently does
not read `CHROMA_URL`; RAG is the normal component that queries Chroma.

The auth stack supplies Firebase project and allowed-email configuration. Browser
CORS configuration controls browser cross-origin behavior; it is not a replacement
for authentication.

Important Q&A: with Firebase enabled, Cloud Run's outer invocation policy allows
`allUsers` so browser Firebase tokens reach the application. The application
then validates Firebase identity and its allowlist on protected routes. Private
RAG and ERE instead use Cloud Run IAM with Google service identity tokens.
Do not say every API route is protected: health and generated API documentation
remain public at the application layer.

### Lines 247-307: Cloud Run service and probes

The service template selects image digest, runtime account, timeout, scaling,
CPU/memory, container port, environment variables and network access.
Startup and liveness probes use `/api/v1/health`. That is not the full live-provider
readiness check and does not prove successful FRED/Jev verification.

`dependsOn` explicitly orders resource creation where the inputs alone do not
express all prerequisites, including permissions. This is deployment ordering,
not the sequence of operations inside a user request.

`deletionProtection: false` is present: do not describe this deployment as protected
against deletion. `pulumi destroy` is a destructive command, not a Q&A inspection step.

### Lines 309-316: outputs

`exports.url`, `exports.image` and the other exports expose deployment results.
Operators can inspect them, and other projects consume them using StackReference.
The frontend consumes the API URL this way rather than embedding a guessed address.

## 5. If asked to open Docker and uv next

Open [services/api/Dockerfile](../../services/api/Dockerfile):

| Instruction | Explanation |
|---|---|
| `FROM python:3.13-slim AS runtime` | Python base image and named runtime stage |
| `COPY --from=...uv:0.12.16` | Copy the uv executable from its tool image |
| `WORKDIR /app` | Working directory for subsequent instructions |
| `UV_PROJECT_ENVIRONMENT=/app/.venv` | Install this image's environment at a known path |
| Shared and service `COPY` statements | Include application source and local package dependencies |
| `uv sync --project services/api --locked --no-dev` | Install from the service project; require an up-to-date lock; exclude dev dependency groups |
| `PATH` / `PYTHONPATH` | Resolve the virtual environment executables and application source |
| `EXPOSE 8000` | Document the container port; does not publish a host port by itself |
| `CMD ... uvicorn ... 0.0.0.0 ... 8000` | Start FastAPI when the container runs, listening beyond container loopback |
| `FROM runtime AS tests` | Derive a separate test image with test dependencies, fixtures and pytest command |

Open [pyproject.toml](../../services/api/pyproject.toml): Python requirement,
runtime packages, pytest dev group and local sources for contracts/ML. Then open
[uv.lock](../../services/api/uv.lock): resolved package versions, source locations,
dependency relationships and artifact hashes. Explain one package entry; do not
read hundreds of lock entries aloud. Edit dependency requirements and regenerate
the lock through uv; do not hand-edit hashes.

`--locked` fails if the lock needs updating; it is not a command to update it.
The repo has component environments, not one root Python installation. The RAG,
API, ERE serving and scientific pipeline environments have different purposes.

## 6. ERE: producing a bundle is separate from serving it

Open [ERE index.js](../../services/ere/pulumi/index.js), then
[pipeline.js](../../services/ere/pulumi/pipeline.js) and
[service.js](../../services/ere/pulumi/service.js).

```mermaid
flowchart LR
    S[Scheduler submission] --> V[Vertex: snapshot, select, validate]
    V --> B[Candidate bundle in Cloud Storage]
    B --> P[Explicit bundleRun promotion]
    P --> E[Private ERE Cloud Run report service]
    A[API: eligible passed factual gate] --> E
    E --> R[Frozen statistical context]
```

In `index.js`, configuration chooses one of:

- `bundleRun`: serve a particular pipeline run's `selection` folder from GCS.
- `bundlePath`: bake a local bundle into an image using a named build context.
- Neither: create pipeline infrastructure without the report service yet.

Both together are rejected. `createPipeline` and `createService` are infrastructure
helper functions, not per-claim analysis functions.

In `pipeline.js`, show the private versioned bucket, `ml/Dockerfile`'s
`ere-pipeline` image, pipeline service account, scoped access, compiled pipeline
spec with its image digest substituted, and the Cloud Scheduler job that submits
a Vertex PipelineJob. The scheduler is paused by default. Creating infrastructure
does not mean a pipeline execution succeeded. The pipeline uses a FRED secret;
the serving service does not need provider keys. If reusing the API-owned FRED
secret, it must exist before the dependent pipeline setup/run; avoid claiming a
universal dependency-free deployment order.

In `service.js`, show the dedicated serving account, GCS read access when needed,
read-only bundle mount or baked bundle, port 8003 and `/api/v1/ready` startup probe.
The loader validates the report bundle. Unlike the API health probe, this startup
check requires a usable bundle. The API stack grants invocation access.

> The pipeline produces candidate reports. Promotion changes bundleRun and applies
> the deployment. A successful pipeline does not automatically change the report
> users receive. Restoring the prior bundleRun and applying it is the configured
> bundle rollback path, provided the prior artifacts remain available.

ERE returns frozen in-sample predictor-selection context. It does not train during
a browser request and does not establish causation or held-out forecast accuracy.

## 7. Likely questions and concise answers

| Question | Answer grounded in this repo |
|---|---|
| What triggers an API deployment? | Running `pulumi up` in the API project with the intended stack. It evaluates configuration/source and applies changes, including the image and service template. The inspected GitHub workflows do not establish automatic deployment on every Git push. |
| Does Pulumi run inside FastAPI? | No. It provisions/configures infrastructure during deployment. FastAPI then runs independently in its container. |
| Why both Compose and Pulumi? | Compose defines local container networking, mounts and startup dependencies. Pulumi defines cloud resources, identities, secret access and deployed service connections. |
| Where is RAG's cloud image built? | In the data stack; the RAG stack consumes its `ragImage` output. Do not assume each service stack builds its own image. |
| Is cloud reranking automatically enabled? | No. The RAG Pulumi default is off and the referenced cloud image excludes the trained reranker. A local artifact directory does not automatically become a cloud mount. |
| Why a VM for Chroma? | The data stack uses a private VM and persistent disk for the database, with network-restricted access. RAG reaches it through VPC connectivity. |
| How does the frontend find the API? | The apps stack reads API and auth outputs, builds the static frontend and releases it with runtime configuration through Firebase Hosting. |
| Why are infrastructure dependencies in npm, not uv? | The Pulumi program is JavaScript; Python application packages are managed separately by uv. |
| What does preview prove? | It proposes infrastructure changes. It does not prove a deployed service, completed pipeline, working user flow or model quality. |
| How do you prove the deployment worked? | Combine deployed resource/revision information, readiness, one real request, correlated logs, response evidence and UI result. |

## 8. Inspection commands for Q&A

From the repository root, if the local Pulumi CLI/backend access is configured:

```powershell
Push-Location services/api/pulumi
pulumi stack ls
pulumi stack
pulumi stack output url
pulumi stack output image
Pop-Location
```

Inspect the current stack before changing anything. In the intended project,
`pulumi preview` shows proposed changes; `pulumi up` applies them and can build,
push and deploy. These are not interchangeable. Do not run `stack init` for an
existing deployment just to inspect it. Do not show decrypted secrets.

The deployment README requires Google Application Default Credentials
(`gcloud auth application-default login`) for provider access. The separate
`gcloud auth login` used by CLI log viewing should not be assumed to satisfy that
requirement. Pulumi backend access and Docker/buildx are also prerequisites.

## 9. Practice sequence

1. Explain the dependency-to-image-to-deployment diagram in 30 seconds.
2. Open `services/api/pulumi/Pulumi.yaml` and `package.json` to identify the runtime.
3. Walk through the API `index.js` section comments without reading every line.
4. Explain its Docker `runtime` target and the `uv sync` command.
5. Follow one StackReference into ERE and explain private invocation.
6. Explain candidate bundle production versus explicit promotion.
7. Finish with a real request's cloud evidence, stating missing stages honestly.

Source guides: [API](../../services/api/pulumi/README.md),
[RAG](../../services/rag_api/pulumi/README.md),
[data](../../services/data/pulumi/README.md),
[ERE](../../services/ere/pulumi/README.md),
[auth](../../services/auth/pulumi/README.md),
[frontend](../../apps/pulumi/README.md).
