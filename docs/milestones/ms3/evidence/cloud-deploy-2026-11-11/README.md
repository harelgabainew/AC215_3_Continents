# Cloud deployment verification: November 11, 2026

**Historical evidence · run by Pam · November 11, 2026 (UTC).** This record checks
the Google Cloud deployment in project `the-antagonist-513806` (`us-central1`),
created from the Pulumi `dev` stacks. It records what was observed in the cloud.
It does not record teammate acceptance, a submitted commit or a quality evaluation.

## MS3 requirement coverage

| MS3 objective | Covered here | Not covered here |
|---|---|---|
| 2. Serverless deployment | API, RAG and ERE run on Cloud Run; web on Firebase Hosting with Google sign-in (screenshot); sign-in gate verified | Browser screenshot of a returned verdict |
| 3. ML workflow with Vertex AI | ERE pipeline run `4640159590015565824` (snapshot → select → validate) succeeded | MiniLM training is not part of this pipeline |
| 4. Production monitoring | Structured logs in Cloud Logging; one request traced across API and RAG; access commands below | Dashboards and alerting policies |
| 5. Working API | Live `/health`, `/ready` and `/analyze` calls with a real FRED-backed verdict | API reference and tests live in [services/api](../../../../../services/api/README.md) and [tests](../../../../../tests/README.md) |
| 1. Advanced training | — | W&B tracking and a Vertex AI training run are not done |

Later record: W&B-tracked training on Vertex AI was completed on November 12 and
is recorded in the [reranker training record](../reranker-vertex-ai-2026-11-12/README.md).

## Deployed resources

Observed with `gcloud run services describe`, `gcloud run jobs executions list` and
`gcloud compute instances list` on November 11, 2026.

| Resource | Type | Revision / state | Image digest |
|---|---|---|---|
| `antagonist-api` | Cloud Run service | `antagonist-api-00007-ghb` | `antagonist/api@sha256:f91adcc17d27…` |
| `antagonist-rag` | Cloud Run service | `antagonist-rag-00002-z5s`, `RERANKER_MODE=off` | `antagonist-data/rag@sha256:52032d2b926d…` |
| `antagonist-ere` | Cloud Run service (private) | `antagonist-ere-00001-62x`, bundle from pipeline run `4640159590015565824` | `antagonist-ere/ere@sha256:30ffb905640c…` |
| `antagonist-ingest` | Cloud Run job | `antagonist-ingest-xd2v6` succeeded 2026-11-10 22:27 UTC (earlier `zsk87` failed) | Same RAG image |
| `chroma` | Compute Engine VM | `e2-micro`, `us-central1-a`, RUNNING, `10.20.0.10` | `chromadb/chroma` |
| Web | Firebase Hosting | https://the-antagonist-513806.web.app returns 200; `/app-config.json` points to the API URL | — |

API URL: https://antagonist-api-dha4u3j3ja-uc.a.run.app

The source commit used to build these images was not recorded at deploy time;
the digests above identify the images. Deployment and redeploy instructions are in
each stack README: [data](../../../../../services/data/pulumi/README.md),
[RAG](../../../../../services/rag_api/pulumi/README.md),
[ERE](../../../../../services/ere/pulumi/README.md),
[auth](../../../../../services/auth/pulumi/README.md),
[API](../../../../../services/api/pulumi/README.md) and
[web](../../../../../apps/pulumi/README.md).

The hosted web app after Google sign-in with an allowlisted account. The header
shows the signed-in account, and the status line reads "Live analysis ready",
which the app shows only after its readiness call to the API succeeds. The
screenshot shows the input form with a claim entered, before submission:

![Hosted web app signed in, showing Live analysis ready and a claim entered](web-app-signed-in.png)

## API checks

Requests were sent with curl at about 12:36–12:38 UTC. Authenticated calls used a
Firebase ID token from an allowlisted Google account, obtained with
`services/auth/pulumi/token-helper.js`. The token is not stored in this record.

| Request | Result |
|---|---|
| `GET /api/v1/health` (no token) | **200** `{"status":"ok"}` |
| `GET /api/v1/examples` (no token) | **401** `UNAUTHENTICATED`: the sign-in gate is enforced |
| `GET /api/v1/ready` (token) | **200** in 50.8 s (cold start): `ready: true`, `mode: live`, 1,000 series — [ready-response.json](ready-response.json) |
| `POST /api/v1/analyze` (token) | **200** in 1.6 s — [analyze-response.json](analyze-response.json) |

Analyze request body:

```json
{"text": "The U.S. unemployment rate increased from May 2024 to June 2024.", "input_type": "single_claim"}
```

Result: contract `0.10.0`, `execution_mode: live`, claim `C1` grounded to `UNRATE`,
verdict **SUPPORTED**. FRED returned 3.9 (May 2024) and 4.1 (June 2024), a change of
+0.2 percentage points, acquired 2026-11-11T12:37:44Z. This matches the
[October 19 recorded example](../../../ms2/evidence/harel-2026-10-19/README.md).
Response `X-Request-ID`: `824cf527b5334867b1403158fd899ad8`.

## Monitoring and logs

The API, RAG and ERE services write JSON logs to stdout/stderr with a `severity`
field. Cloud Run sends them to Cloud Logging, where they appear as `jsonPayload`.
The API forwards its request ID to RAG, and both log it as `correlation_id`.

The trace for the analyze request above is in
[request-trace-logs.json](request-trace-logs.json) (11 entries):

| Service | Event | Duration |
|---|---|---|
| `antagonist-api` | `jev_stage_completed` × 5 (count, spans, attributes, groups, joint relation) | 79–127 ms each |
| `antagonist-rag` | `search_completed` (top match `UNRATE`, `reviewed_alias`), `request_completed` | 183 ms |
| `antagonist-api` | `jev_stage_completed` (source, calculation) | 124 ms, 102 ms |
| `antagonist-api` | `argument_completed`, `request_completed` (status 200) | 1,469 ms, 1,476 ms |

What is logged: request path, method, status code and duration; Jev stage, model,
call count and token usage; RAG query hash, candidates and rerank time; analysis
and claim counts. Claim text is logged as a hash, not raw text.

### How to read the logs

```powershell
# One request across all services
gcloud logging read 'jsonPayload.correlation_id="<request id>"' --project the-antagonist-513806

# Recent logs for one service (antagonist-api, antagonist-rag or antagonist-ere)
gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="antagonist-api"' --project the-antagonist-513806 --limit 20

# Errors from any Cloud Run service
gcloud logging read 'resource.type="cloud_run_revision" AND severity>=ERROR' --project the-antagonist-513806 --limit 20

# Ingest job
gcloud logging read 'resource.type="cloud_run_job" AND resource.labels.job_name="antagonist-ingest"' --project the-antagonist-513806 --limit 20

# ERE pipeline validation summaries
gcloud logging read 'jsonPayload.message="bundle_validated"' --project the-antagonist-513806 --limit 5
```

In the console: **Logging → Logs Explorer** for all logs, **Cloud Run → service →
Metrics** for request count, latency, errors and instances, and **Vertex AI →
Pipelines** for pipeline step logs.

## Vertex AI pipeline run

Pipeline `ere-bundle`, job `4640159590015565824`, read from the Vertex AI REST API
and Cloud Logging on November 11 — [ere-pipeline-run.json](ere-pipeline-run.json).

| Step | State | Start (UTC) | End (UTC) |
|---|---|---|---|
| `snapshot` | SUCCEEDED | 2026-11-09 07:06:54 | 07:12:51 |
| `select` | SUCCEEDED | 07:12:52 | 07:15:46 |
| `validate` | SUCCEEDED | 07:15:46 | 07:18:20 |

![Vertex AI pipeline run 4640159590015565824 with snapshot, select and validate completed](vertex-pipeline-run.png)

The console shows times in MST (UTC−7); the table above uses UTC.

Pipeline state: `PIPELINE_STATE_SUCCEEDED`. Parameters: vintage `2026-11-05`, bundle
root `gs://the-antagonist-513806-ere-bundles/ere/runs`. Service account
`ere-pipeline@the-antagonist-513806.iam.gserviceaccount.com`.

The `validate` step's `bundle_validated` log reports:

- run `70d49a24e016…`, snapshot `a138ba06de40…`, report SHA-256 `88f46775b0fa…`;
- 3 lags; BIC 470.45021472689746;
- retained predictors: industrial production, policy rate, business loans;
- removed predictors: CPI, retail sales, oil price;
- compared with the [stage 1 reviewed run](../ere-stage1-2026-11-06/README.md):
  lag order and removed predictors match. The BIC differs from the reviewed
  470.45021472689757 only in the 14th significant digit, so the exact-equality flag
  `bic_matches` is `false`. The comparison is informational and does not fail the run.

The ERE service logged `ere_bundle_loaded` at 2026-11-09 07:21 UTC after this
bundle was promoted with `bundleRun`. This record does not include a request to
the ERE service.

## Limits

- **The trained MiniLM reranker is not used in the cloud.** `antagonist-rag` runs
  with `RERANKER_MODE=off` because the trained weights are not in the image. This
  request's ranking came from a reviewed alias match and EmbeddingGemma search.
- **No training run.** W&B tracking and a Vertex AI training job for MiniLM are not done.
- **No dashboards or alerts.** Monitoring is logging and Cloud Run's built-in metrics.
- **One claim.** This shows the deployed path works; it is not an accuracy
  evaluation. FRED revisions can change later results.
- **Access.** The API admits only allowlisted Google accounts
  ([auth stack](../../../../../services/auth/pulumi/README.md)). During these checks
  the list held one account. Later on November 11 it was expanded to seven,
  including the course TA's account, and applied to `antagonist-api` as revision
  `antagonist-api-00008-xjd`, then `antagonist-api-00009-4l7` (same image).
- **No browser result screenshot.** The web app screenshot shows sign-in and
  readiness; the verdict for a submitted claim is shown through the API response above.
