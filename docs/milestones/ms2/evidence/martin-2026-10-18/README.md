# Martin -> Harel: local runtime and model handoff

Date: October 18, 2026. Publication branch: `ms2/martin-runtime-data`.
Tested checkout: `9fa87067b6317848fca3441c6eb342a687160c7f`.
Pam is unavailable; Martin owns her runtime workstream.

**Result: the base stack and trained reranker run on Martin's Windows machine.**
This is not completion of all M1-M4 tasks or final milestone acceptance.

## Verified

| Check | Result | Evidence |
|---|---|---|
| Environment | Windows 11 Pro; Docker client/server 29.7.2, Compose 5.5.1, Linux x86_64 containers | [Environment](environment.json) |
| Startup | Ingestion exited 0 after 893 seconds (14m 53s); API, RAG and web healthy | [Startup](startup.json), [Compose status](compose-status.json), [images](images.json) |
| Retrieval readiness | 1,000 series, 1,288 chunks; catalog, encoder and document identities recorded | [RAG readiness](rag-readiness.json) |
| Live analysis readiness | HTTP 200, `ready: true`, `mode: live`; frontend health HTTP 200 | [API readiness](api-readiness.json), [startup](startup.json) |
| Checkpoint restore | Versioned release downloaded; archive, manifest and all seven checkpoint-file hashes passed | [Checksums and release reference](checksums.json) |
| Model runtime | `mode: active`, `available: true`; model `cross-encoder-16cd8f0835fdc919`, policy `preserve-rules-dollar-basis-v2`; artifact mount read-only | [RAG readiness](rag-readiness.json), [environment](environment.json) |
| Actual reranking | Five semantic candidates, all `status: applied`; `PAYNSA` moved 2 -> 1 and `PAYEMS` moved 1 -> 2 | [Request](search-request.json), [response/context](search-response.json) |

The query explicitly requests payroll **without seasonal adjustment**. The first
returned context is `PAYNSA#2`, monthly, not seasonally adjusted, in thousands of
persons. This demonstrates query -> metadata retrieval -> trained reranking.
It does not establish that the raw claim is supported by the live parser or that
its numerical predicate is true. Cosine distances and reranker logits are not
truth probabilities.

Saved captures were made around 11:14-11:19 UTC-03. Before publication, live
readiness was rechecked at 11:24 and five-candidate ranking at 11:26 UTC-03;
archive/file hashes and the read-only mount were also reverified.
See the [summary](acceptance-summary.json).

## Commands and results

Executed from the original repository root with an ignored local credential
file and the restored checkpoint under the ignored artifact directory:

```powershell
docker compose up --build -d
docker compose ps -a
Invoke-RestMethod http://127.0.0.1:8001/ready
Invoke-RestMethod http://127.0.0.1:8002/api/v1/ready
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5175/healthz
```

Startup and these status/readiness checks passed as described above. The long
first ingestion completed normally; it was not a timeout failure.

The saved retrieval request was also repeated successfully:

```powershell
$request = Get-Content -Raw .\docs\milestones\ms2\evidence\martin-2026-10-18\search-request.json
$response = Invoke-WebRequest -UseBasicParsing -Method Post `
    -Uri http://127.0.0.1:8001/search -ContentType application/json -Body $request
$hits = ConvertFrom-Json -InputObject $response.Content
$hits | Select-Object id, chunk_id, reranking
```

Checkpoint source: [series-reranker-v1 release](https://github.com/harelgabainew/the-antagonist/releases/tag/series-reranker-v1).
The [checksum record](checksums.json) identifies the archive, manifest, seven
files and accompanying attribution files. Weights/archives are not committed.

## Boundaries and open work

- **Not a clean checkout:** Martin deliberately used the existing working
  directory. Pre-existing modified font/snapshot files and untracked editor
  settings remain untouched and are not included in this branch's handoff
  commit. The built frontend therefore cannot be claimed to match clean Git
  bytes exactly.
- No application code, runtime configuration, dependency locks, catalog,
  contracts or model weights were changed for this handoff.
- Root credentials remain ignored; no key or expanded container environment is
  included. This is not a complete credential/security review.
- M2 remains open beyond the saved retrieval example: independent 12-case
  labeling, broader semantics review, supported/refuted/abstention calculations,
  date checks, actual collection name and data-card review are not recorded.
- M3 remains open beyond read-only mounting: restart/index reuse, deliberate
  missing-model fallback, other failure checks, runbook corrections and stale
  Makefile target removal are not recorded.
- No broad offline/browser/live smoke suites or new independent benchmark were
  run for this publication. New-branch and final-candidate CI are not claimed.

## Harel's next actions

1. Review this evidence and integrate the handoff commit into the release
   candidate. The branch is based on the tested checkout, not on Harel's model
   branch; no model/UI work is replaced.
2. Use the startup time, index counts, verified release/model identity and
   query/context example in the runtime/data slides, retaining the limitations.
3. Coordinate the remaining Martin checks and independent label review; do not
   mark all M1-M4 tasks complete from startup alone.
4. Run combined-candidate CI and final live checks, rehearse both components,
   then freeze the submission branch/hash. Harel's review is still pending.
