# November 12 hosted application checks

These are real requests from an allowlisted, signed-in account using the
[hosted application](https://the-antagonist-513806.web.app). They supplement, rather
than replace, the [November 11 deployment and logging evidence](../cloud-deploy-2026-11-11/README.md).
No infrastructure was redeployed and no new training run was launched for these
checks.

## Hosted service responding

Both calls used `POST https://antagonist-api-dha4u3j3ja-uc.a.run.app/api/v1/analyze`
and returned HTTP 200 with contract `0.10.0` and `execution_mode: live`.

| Check | Captured UTC | X-Request-ID | Actual result |
|---|---|---|---|
| Single unemployment claim | 2026-11-12 15:47:23.483 | `1249d4e11ba6411aa5315e6731f6651f` | SUPPORTED: UNRATE rose from 3.9 in May 2024 to 4.1 in June 2024 |
| Linked monthly CPI/unemployment argument | 2026-11-12 15:45:22.668 | `c22ca3d4aa93437583259c5938a9e3bb` | Both facts SUPPORTED; gate passed; ERE diagnostic completed; relationship not assessed |

The saved receipts contain the submitted body, HTTP status, returned request ID
and complete JSON response. Authorization headers, cookies and account identity
were not captured. The screenshots are actual hosted UI results, not mockups:

- [Single-claim receipt](single-claim.json) and [hosted screenshot](single-claim.png).
- [ERE argument receipt](ere-argument.json) and [hosted screenshot](ere-argument.png).
- Cropped [factual cards](ere-claims.png) and [statistical context](ere-context.png)
  make the same result legible in the presentation.

The account header is excluded or masked. The response's extraction-completeness
diagnostics and limitations are retained in the JSON; a successful numerical
check does not certify complete extraction.

### Exact ERE example

```text
CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.
```

The CPI observations were 255.802 and 257.042: a 0.48475 percent monthly increase,
above the stated 0.4 percent. UNRATE fell from 13.2 to 11.0. These facts passed the
factual gate, permitting the separate statistical call.

The service returned `status: completed`, `code: diagnostic_completed`,
`predictor_retained: false`, three lags and BIC `470.45021472689746`. Its identities
match the previously recorded frozen bundle:

- Run: `70d49a24e01625f893ff82c8e52e31caa8cc960574d955bc37a5f17baf2ca892`.
- Snapshot: `a138ba06de40200f99416ac58efdae91fe094e378fa4aafac4a90bf6c3b74d90`.
- Report SHA256: `88f46775b0faa218a85cf7a7f22a1e8190f59b906a48e53084f31e541fd7db01`.

This is **in-sample predictor-selection context**, not an assessed inference,
held-out forecast, calibrated uncertainty or causal conclusion. CPI not being
retained does not prove that the argument is false. Ordinary year-over-year
inflation is not this profile. Cloud reranking remains disabled.

## Monitoring and access

Cloud Logging and the successful Vertex jobs are documented in the
[cloud evidence](../cloud-deploy-2026-11-11/README.md) and
[training experiment](../../../../../experiments/pam/reranker-vertex-ai/README.md).
The [API runbook](../../../../../infra/runbooks/README.md) and component guides
describe log access. For the new ERE request, the read-only CLI query was:

```powershell
gcloud logging read 'resource.type="cloud_run_revision" AND jsonPayload.request_id="c22ca3d4aa93437583259c5938a9e3bb"' --project=the-antagonist-513806 --limit=10 --format=json --quiet
```

It returned `PERMISSION_DENIED` for all log views. Therefore no fresh correlated
Cloud Logging trace or new revision/image metadata is claimed here. Use the
actual November 11 trace as dated monitoring evidence. No IAM settings were
changed. Teaching-staff invocation has not been independently confirmed.

For API reproduction, use the [root quickstart](../../../../../README.md#milestone-3-quickstart).
Health, Swagger documentation and OpenAPI are public; readiness, examples and
analysis require an allowlisted Firebase ID token. Do not commit the token.

## Validation

Commands ran from the repository root on November 12:

| Exact command | Result and scope |
|---|---|
| `just test` | Passed: API 3,774; RAG 87 passed, 2 skipped; ML/export 22. Frontend container build passed using cached checks; no new frontend count inferred from cache |
| `docker build --target tests -f experiments\pam\reranker-vertex-ai\Dockerfile -t antagonist-ms3-training-tests .` | Passed |
| `docker run --rm --network none antagonist-ms3-training-tests` | 24 passed; offline training-boundary and pipeline-step tests |
| `uv run --project services\ere\vertexpipeline --locked python experiments\pam\reranker-vertex-ai\vertexpipeline\pipeline.py --check` | Passed; committed pipeline specification matches source |
| `just smoke` | Passed after removing unnecessary application-environment synchronization; real local browser-proxy/API path, one-, two- and three-claim cases |
| `uv run --no-project --python 3.13 python -m unittest discover -s tests\unit -p test_data_integrity.py` | 10 passed |
| `uv run --no-project --python 3.13 python scripts\check_data_integrity.py` | Passed; 183 files, with all 174 existing registry records unchanged |

The earlier `just smoke` attempt failed before executing the script because uv
could not remove a locked Windows application-package directory. The recipe now
uses `uv run --no-project --python 3.13 python scripts/smoke_test.py`: this
standard-library-only client does not need application dependency installation.
The [direct smoke receipt](local-smoke.json) separately preserves a successful run
of the same script through the local proxy; it is **local**, not cloud evidence.

These checks do not establish held-out model quality, independent artifact
recovery, staff access, a measured team rehearsal or Canvas submission. The
recorded training results and W&B screenshots are under the
[experiment](../../../../../experiments/pam/reranker-vertex-ai/README.md).
