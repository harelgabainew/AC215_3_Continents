# Index and model recovery

The repository stores pinned metadata, policies, code and training evidence.
Chroma vectors, downloaded encoders and trained model artifacts are generated
state. Normal live analysis does not persist observation histories. Chroma now
has a DVC-managed backup in private Google Cloud Storage; encoder and reranker
weights are restored separately.

The [November 4 inventory](../../docs/data-inventory.md) distinguishes the historical
pointer below from the stopped local volume inspected then and prepared data versions.
The [data guide](../../data/README.md) explains Git source-data integrity checks.
Harel's November 4 inspection lacked ADC, so authenticated GCS recovery was
unverified there. Do not treat that inspection or the October rehearsal as
current access evidence.

**November 12 scope note:** the [November 11 cloud record](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records a separate ERE pipeline bundle in GCS and a serving bundle-load event.
It does not establish publication or independent restore of the prepared DVC
index/model/history candidates, or recovery of the original November 6 pilot.
Cloud ERE promotion/rollback is implemented in the
[ERE stack guide](../../services/ere/pulumi/README.md#deploy-and-promote);
it is not the DVC procedure below.

## DVC setup and access

Run these commands in **PowerShell**, from the repository root. Install the
[Google Cloud CLI for Windows](https://cloud.google.com/sdk/docs/install#windows)
if needed, then reopen the terminal so `gcloud` is on PATH.

```powershell
uv tool install "dvc[gs]==3.67.1"
gcloud auth application-default login
gcloud auth application-default set-quota-project ac215-508919
dvc pull -r gcs
dvc status --cloud -r gcs
```

Require the pull to download all declared outputs into an initially empty cache
and verify their contents. In the November 4 unauthenticated check, DVC 3.67.1
printed an in-sync message despite preceding HTTP 401 errors and an empty cache.
A zero exit from `status --cloud` alone does not prove remote availability.

DVC 3.67.1 was used for the recorded recovery. This is a host operator tool,
not a dependency of the API or RAG containers. `gcloud auth login` alone does not
configure the Application Default Credentials used by DVC.

The committed [DVC configuration](../../.dvc/config) defines `gcs` as
`gs://dvc-the-antagonist/dvc`, in project `ac215-508919`. Do not add it again on
each checkout. Use `-r gcs` explicitly, including if an older local remote is
configured.

The bucket owner grants each teammate access using their own Google account:

- **Storage Object Viewer** on the bucket for download-only users.
- **Storage Object Admin** on the bucket for publishers.
- **Service Usage Consumer** on the quota project if required to set the ADC
  quota project. Bucket access alone does not grant this project permission.

Keep public access prevention enabled. Authentication is individual; do not
share a service-account key, commit credential files, or put them in an image.
The ADC quota-project command updates local credentials, not the repository.
The FRED key is not needed for DVC or this index-recovery test.

## What the backup contains

[data/index-backup.dvc](../../data/index-backup.dvc) identifies the complete
`data/index-backup/` bundle. Its contents are outside Git:

- `chroma/`: the **whole** persistent Chroma directory, including SQLite and the
  vector-index files. SQLite alone is not a sufficient backup.
- `manifest.json`: catalog hash, embedding model/revision, document-policy
  version, creation time and the checkout used when taking the backup.
  `backup_checkout` is not a claim about the original ingestion commit.

The [data card](../../docs/research/data-card.md) explains raw metadata versus
cleaned documents. The backup does not contain FRED observation histories,
encoder weights, reranker weights or application credentials. DVC uses content
hashes to link a Git version of the pointer to the remotely stored bundle.
`dvc pull` downloads the bundle; it does **not** restore the live Docker volume.

## Restore into an isolated volume

The [October 19 recovery evidence](../../docs/milestones/ms2/evidence/dvc-restore-2026-10-19.json)
records a successful download with an initially empty cache and a restore
without ingestion. The original database was mounted read-only for comparison,
and its file hashes were unchanged.

Prerequisites: Docker Desktop running, the RAG image already built as
`the-antagonist-rag`, and the pinned embedding model already present in
`the-antagonist_hf-cache`. This procedure reuses that encoder cache read-only.
It is not evidence of a cold-machine model download. Stop on any failed command.

First download the pointer's contents into an independent DVC working directory.
This avoids accidentally using the repository's existing backup or cache:

```powershell
$repo = (Get-Location).Path
$scratch = Join-Path $repo ("artifacts\antagonist-dvc-check-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path "$scratch\download" -ErrorAction Stop | Out-Null
Copy-Item data\index-backup.dvc "$scratch\download\index-backup.dvc"
Set-Location "$scratch\download"
dvc init --no-scm
dvc cache dir --local "$scratch\cache"
dvc remote add gcs gs://dvc-the-antagonist/dvc
dvc pull -r gcs
dvc status --cloud -r gcs
Set-Location $repo
```

Create a new volume and copy all database files. The copy refuses a nonempty
target. Do not substitute the live `the-antagonist_chroma` volume:

```powershell
$testName = "antagonist-dvc-check-" + [guid]::NewGuid().ToString("N")
docker volume create $testName
docker run --rm --network none `
  --mount "type=bind,source=$scratch\download\index-backup,target=/backup,readonly" `
  --mount "type=volume,source=$testName,target=/restore" `
  --entrypoint python the-antagonist-rag -c "from pathlib import Path; import shutil; assert not any(Path('/restore').iterdir()), 'Target must be empty'; shutil.copytree('/backup/chroma', '/restore', dirs_exist_ok=True)"
```

Start a Chroma server on the restored volume and **only** RAG, not Compose
ingestion. They share an internal network with no host ports or internet access,
and no provider credentials are supplied. Reranking is deliberately off: this
tests index recovery, not the separate model release.

```powershell
docker network create --internal $testName
docker run --detach --name "$testName-chroma" --network $testName --network-alias chroma `
  --mount "type=volume,source=$testName,target=/data" `
  --env ANONYMIZED_TELEMETRY=FALSE chromadb/chroma:1.5.9
```

Wait for the restored Chroma server before starting RAG. This probe uses the
already-built RAG image as a temporary HTTP client on the internal network; it
does not start ingestion or load a model. If the server is still starting, rerun
the probe after checking its logs. Stop if it cannot become ready.

```powershell
docker run --rm --network $testName --entrypoint python the-antagonist-rag -c "from urllib.request import urlopen; response = urlopen('http://chroma:8000/api/v2/heartbeat', timeout=5); assert response.status == 200"
if ($LASTEXITCODE -ne 0) { throw "Restored Chroma is not ready; inspect its logs before continuing." }

docker run --detach --name $testName --network $testName `
  --mount "type=volume,source=the-antagonist_hf-cache,target=/root/.cache/huggingface,readonly" `
  --env CHROMA_URL=http://chroma:8000 `
  --env HF_HUB_OFFLINE=1 --env TRANSFORMERS_OFFLINE=1 `
  --env RERANKER_MODE=off the-antagonist-rag
docker logs --tail 20 $testName
```

Wait for `Application startup complete`, then probe real HTTP inside the
container. The semantic query tests that the restored vector index is usable,
not that its top-five ranking is an independent quality benchmark:

```powershell
$probe = @'
import json, math
from urllib.request import Request, urlopen
base = 'http://127.0.0.1:8001'
with urlopen(base + '/ready', timeout=10) as response:
    ready = json.load(response)
assert ready['ready'] and ready['count'] == 1000 and ready['chunk_count'] == 1288
print(json.dumps(ready))
for body in [{'query': 'UNRATE', 'top_k': 1},
             {'query': 'U.S. civilian unemployment rate', 'top_k': 5, 'semantic_only': True}]:
    request = Request(base + '/search', data=json.dumps(body).encode(),
                      headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=60) as response:
        rows = json.load(response)
    assert len(rows) == body['top_k']
    assert len({row['id'] for row in rows}) == len(rows)
    assert all(math.isfinite(row['distance']) for row in rows)
    assert all(row['catalog_fingerprint'] == ready['catalog_fingerprint']
               and row['embedding_revision'] == ready['embedding_revision']
               and row['document_version'] == ready['document_version'] for row in rows)
    if not body.get('semantic_only'):
        assert rows[0]['id'] == 'UNRATE' and rows[0]['match_type'] == 'exact_id'
    print(json.dumps([{'id': row['id'], 'chunk_id': row['chunk_id'],
                      'distance': row['distance']} for row in rows]))
'@
$probe | docker exec -i $testName python -
```

For the recorded snapshot, expect 1,000 series and 1,288 chunks. A later snapshot
may intentionally change those counts: review its manifest and matching code
before changing the assertions.

After saving the results, remove **only the named test resources**:

```powershell
docker stop $testName "$testName-chroma"
docker rm $testName "$testName-chroma"
docker network rm $testName
docker volume rm $testName
```

The scratch download can be removed separately after inspecting its exact path.
Do not delete the live Chroma volume or the encoder cache. For real recovery,
retain the verified replacement volume and deliberately wire it into Compose
while the application is stopped; do not start ingestion against it first.

## Publishing a new snapshot

Backups are manual, not part of every startup:

1. After successful ingestion, capture `/ready` and the runtime image ID. Stop
   **all** processes using Chroma with `docker compose stop`; verify they exited.
2. Move the old local `data/index-backup/` bundle to a separate, explicitly named
   temporary location. Create a fresh `data/index-backup/` directory.
3. Copy the entire stopped database with
   `docker cp the-antagonist-chroma-1:/data data\index-backup\chroma`.
   Do not merge a new copy into an old backup directory.
4. Write a new `manifest.json` using the actual catalog hash, embedding
   model/revision, document policy, UTC creation time and backup checkout.
   Include captured counts and runtime image ID when available. Never copy an
   old manifest unchanged onto a different snapshot.
5. Run `dvc add data\index-backup`, then `dvc push -r gcs` and
   `dvc status --cloud -r gcs`. Publish only after those commands succeed.
6. Commit the updated `data/index-backup.dvc` pointer and relevant code/policies,
   not the database or credentials. Repeat the isolated recovery check.

Old Git pointers need their corresponding remote objects to remain available.
Do not run DVC garbage collection or manually remove remote objects without
deciding which historical snapshots must remain restorable.

If no compatible snapshot exists, use the [RAG startup/rebuild procedure](../../services/rag_api/README.md).
Ingestion writes through the Chroma server, so RAG can keep running. Rebuilding from pinned
metadata needs no FRED key, but the initial encoder download needs network
access. This is rebuilding, not restoring a saved index.

## Model and historical recovery

For the selected MiniLM runtime model, restore the existing private release using
the [checksum-verified handoff instructions](../../docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).
Retraining is not required. Exporting a different completed run is a separate
[development operation](../../services/rag_api/README.md#candidate-reranker). Exports
are immutable and include all weights/tokenizer/configuration hashes. Recreate
RAG and check availability and active mode. Missing weights preserve retrieval;
`RERANKER_MODE=off` disables loading. This does not rebuild or delete Chroma.
No checkpoint is automatically downloaded at startup.

The retired selector/verdict source and data are preserved at `60acff1`;
use the [separate-checkout recovery instructions](../../docs/research/retired-models.md).
Their old local artifacts are not used by the current API.

The previous frontend is recoverable from `a9f62a7:apps/web-legacy`. Inspect or
recover individual files with Git; avoid overwriting unrelated current work.

The October 19 rehearsal establishes Chroma snapshot recovery on Martin's
machine with a warmed encoder cache. Model recovery, cold-machine acceptance and
full application/FRED checks are separate; they are not established by it.

This runbook restores the metadata index and existing local reranker. The
[ERE pipeline](../../services/ere/vertexpipeline/README.md) now writes separate
history snapshots and in-sample selection bundles, with manual cloud revision
promotion. The DVC index backup contains none of those outputs. Independent
bulk recovery, held-out forecasting and MiniLM cloud training remain separate
unfinished work; a successful pipeline run does not establish them.
