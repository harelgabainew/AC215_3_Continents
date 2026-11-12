# ERE report bundle pipeline (Vertex AI Pipelines)

**Current implementation · reconciled November 12, 2026.** The pipeline and
offline step tests are implemented (stubbed Secret Manager/runner and a stage 1
bundle rebuilt from committed evidence). Separately, Vertex AI run
`4640159590015565824` succeeded on November 9, 2026; see the
[cloud deployment evidence](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md#vertex-ai-pipeline-run).
Its bundle was promoted and loaded by ERE; no cloud diagnostic request is
recorded there. No cloud commands or tests were rerun for this documentation pass.
Deployment and triggering are in
[`services/ere/pulumi`](../pulumi/README.md) (the `antagonist-ere` stack).

The pipeline `ere-bundle` produces a **new** ERE report bundle entirely in Google
Cloud with the existing [offline ERE pilot](../../../ml/README.md#offline-ere-pilot):
the same `antagonist_ml.ere.runner` and `antagonist_ml.ere.artifacts` code as a
local run, in the `ml/Dockerfile` image.

## Layout

| Path | Role |
|---|---|
| [`ere_pipeline_steps/`](ere_pipeline_steps/) | Step code: `snapshot.py`, `select.py`, `validate.py`, shared checks in `common.py`. Standard library only; `antagonist_ml` is imported inside each `main`. |
| [`pipeline.py`](pipeline.py) | KFP v2 wiring only: three container components, parameters, ordering, resources, caching off |
| [`ere_pipeline.yaml`](ere_pipeline.yaml) | **Generated** by `pipeline.py`; never edit by hand |
| [`tests/`](tests/) | Offline step tests |

The `ml/Dockerfile` target `ere-pipeline` is the `ere` image plus
`ere_pipeline_steps/` copied to `/app/ere_pipeline_steps`. Each step runs as
`python -m ere_pipeline_steps.<step>` from `/app` with the image's `/app/.venv`
Python.

## What it does and does not do

| Step | Behavior |
|---|---|
| `snapshot` | Reads the FRED key from Secret Manager at runtime (metadata-server token, REST `:access`), then runs `runner snapshot` at the pinned `vintage` into `<run>/history/`. The key and token are never logged. |
| `select` | Runs `runner select` on that snapshot into `<run>/selection/`. No FRED calls. |
| `validate` | Loads `<run>/selection/` with `load_bundle`, the validator the ERE service uses, and logs a `bundle_validated` summary: `run_id`, report SHA256, snapshot id, vintage, lags, BIC, retained/removed predictors. Fails on an invalid bundle (`bundle_invalid`). |

Runner exit codes pass through unchanged; argument, location and secret failures
exit 1, and an unexpected exception also exits 1. Each failure logs `step_failed`
(see [Logging](#logging)).

- **Not the reviewed bundle.** Each run is a new acquisition with new timestamps,
  so its `snapshot_id` and `run_id` differ from the
  [stage 1 record](../../../docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md).
  The pinned vintage constrains acquisition, but does not guarantee byte-identical
  bundles or fitted results. The recorded cloud run matched the reviewed lag order
  and removed predictors; its BIC was 470.45021472689746 versus the reviewed
  470.45021472689757, so exact BIC equality was false. `validate` reports
  whether the BIC (470.45021472689757), removed predictors and lag order match the
  reviewed run. The comparison is informational and never fails the run.
- **No automatic promotion.** Nothing changes the serving ERE service. A person
  reviews a validated run, then in `services/ere/pulumi` runs
  `pulumi config set bundleRun <pipeline job name>` and deploys.
- In-sample predictor-selection diagnostic only, with the same limitations as the
  offline pilot. No forecasting, held-out evaluation or causal assessment.
- Not a MiniLM training pipeline: no W&B tracking or Vertex MiniLM training job
  is established by this run. GCS bundle outputs do not establish publication
  or independent restore of the separate DVC candidates or original local pilot.
- Caching is disabled on every task. Steps are not retried: run directories are
  immutable and the runner refuses existing outputs.

## Interface

Every component uses the literal image `__ERE_PIPELINE_IMAGE__`; the Pulumi
program replaces it with the pushed `ere-pipeline` image digest. There are no
other placeholders.

| Parameter (string) | Meaning |
|---|---|
| `bundle_root` | `gs://BUCKET/path`, no trailing slash (for example `gs://BUCKET/ere/runs`) |
| `fred_secret` | Secret Manager version name `projects/P/secrets/S/versions/latest` (or a version number) |
| `vintage` | FRED realtime date, default `2026-11-05` |

Outputs, keyed by the Vertex pipeline job name:

```text
<bundle_root>/<pipeline job name>/history/     # raw FRED responses + snapshot manifest
<bundle_root>/<pipeline job name>/selection/   # manifest.json, profile.json, report.json
```

Steps write through the Cloud Storage FUSE mount Vertex provides
(`gs://BUCKET/path` → `/gcs/BUCKET/path`). They reject malformed URIs, `.`/`..` or
empty path segments, and job names outside `[a-z0-9-]`.

The pipeline's service account needs:

- `roles/secretmanager.secretAccessor` on the FRED secret;
- object create/read access on the bundle bucket (for example
  `roles/storage.objectUser`, scoped to the bucket);
- outbound HTTPS to `api.stlouisfed.org` (default Vertex networking).

## Logging

Each step writes one JSON object per line to **stdout** and nothing else (stdlib
`logging`, no extra dependency; `common.setup_logging`). The shape matches the
services' logs (`services/api/src/antagonist_api/logger.py`), with pipeline
context added:

| Field | Value |
|---|---|
| `timestamp`, `asctime` | RFC 3339 UTC time; the services' `asctime` text |
| `severity`, `levelname` | Python level name (`INFO`, `WARNING`, `ERROR`) |
| `name`, `message` | Logger (`ere_pipeline.<step>`, `py.warnings`, …) and event name |
| `service` | `ere-pipeline` |
| `step` | `snapshot`, `select` or `validate` |
| `pipeline_job`, `correlation_id` | The Vertex pipeline job name; the correlation key for a run |
| others | Event fields below; `error_type` and `traceback` on unexpected exceptions |

| Event | Step | Fields |
|---|---|---|
| `step_started` | all | `bundle_root`; snapshot also `vintage` and the `fred_secret` resource name (never its value) |
| `fred_key_loaded` | snapshot | `fred_secret` name only |
| `runner_started` | snapshot, select | `command`, `output_uri`; snapshot `vintage`, select `snapshot_uri` |
| `runner_completed` | snapshot, select | the same, plus `exit_code`, `duration_ms`, `runner_output` and `runner_errors` (the runner's own stdout/stderr lines, captured and parsed as JSON where possible) |
| `bundle_validated` | validate | `bundle_gcs_uri`, `run_id`, `report_sha256`, `snapshot_id`, `data_vintage`, `selected_lags`, `bic`, `retained_predictors`, `removed_predictors`, `claim_predictor_retained`, `reviewed_comparison` (informational) |
| `bundle_invalid` | validate | `bundle_gcs_uri`, loader `error_code` |
| `step_completed` | all | `exit_code`, `duration_ms` |
| `step_failed` | all | `error_code`, `error_message` (fixed, sanitized text), `exit_code`, `duration_ms` |

Locations are logged as `gs://` URIs, never `/gcs` paths. `LOG_LEVEL` (default
`INFO`) sets the level. Credentials are kept out of logs in three ways: the
`httpx`/`httpcore` loggers are set to `WARNING` before the runner runs (httpx
logs each request URL at `INFO`, and FRED URLs carry the key); the FRED key and
metadata token are never passed to a log call; and every line, tracebacks
included, is redacted for `api_key=…`, `Bearer …` and the literal key and token
values. Secret Manager response bodies are never logged.

Vertex AI sends a step's stdout/stderr to Cloud Logging. The stored
[cloud run JSON](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/ere-pipeline-run.json)
records `bundle_validated` as `jsonPayload`, including `severity: INFO`.
This is one recorded event, not verification of every log path. If a run shows lines
as `textPayload` instead, search the text (the job name appears on every line).
Steps log to stdout so that an unparsed line is not shown as `ERROR`.

Logs Explorer queries (replace `<job>` with the pipeline job name):

```text
jsonPayload.service="ere-pipeline" AND jsonPayload.pipeline_job="<job>"
jsonPayload.service="ere-pipeline" AND jsonPayload.message="step_failed"
jsonPayload.service="ere-pipeline" AND jsonPayload.message="bundle_validated"
textPayload:"<job>"
```

In the console: **Vertex AI > Pipelines > Runs >** the run **>** select a step
node and open its logs, or paste a query into **Logging > Logs Explorer**.

## Recompile and test

The isolated uv project pins `kfp==2.18.0`. From the repository root:

```powershell
uv run --project services/ere/vertexpipeline --locked python services/ere/vertexpipeline/pipeline.py
uv run --project services/ere/vertexpipeline --locked python services/ere/vertexpipeline/pipeline.py --check
uv run --project services/api --locked python -m pytest -q services/ere/vertexpipeline/tests
```

The first command rewrites `ere_pipeline.yaml`; commit it with the `pipeline.py`
change. `--check` compiles to a temporary file and exits non-zero if the committed
specification is stale. The tests use the API environment, which has
`antagonist_ml` without the scientific extra, plus PyYAML and pytest. They need
no network, GCP or Docker. They also check that every log line is JSON with
`service`, `step`, `pipeline_job` and `severity`, that failures log `step_failed`
with the step's exit code, and that the FRED key and token never appear, including
in a key-bearing httpx message and a traceback.

## Deploy and run

[`services/ere/pulumi`](../pulumi/README.md) (the `antagonist-ere` stack) builds
and pushes the `ere-pipeline` image, substitutes its digest into the spec, and
creates a **paused** Cloud Scheduler job. That job submits the spec **inline** as
`pipelineSpec` in a Vertex `pipelineJobs.create` request, because the REST
`templateUri` field does not accept `gs://` paths. The uploaded
`gs://…/pipelines/ere_pipeline-<hash>.yaml` object is a reviewable record of what
is submitted, not something Vertex reads. Cloud Scheduler refuses to run a paused
job, so start a run with the stack's command, which resumes, runs and pauses it:

The exported command uses Bash (`eval`, `&&` and `sleep`), not PowerShell:

```sh
eval "$(pulumi stack output runCommand)"   # from services/ere/pulumi
```

or use **Resume**, **Force run**, then **Pause** in the Cloud Scheduler console.
