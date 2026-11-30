# Data versions and recovery

The [current inventory](../docs/data-inventory.md) maps the catalog, examples,
evaluation sets, historical observations, model artifacts and indexes. Its
[machine-readable baseline](inventory-2026-11-04.json) records local presence and
provenance on November 4, 2026. An ignored file on one machine is not a remotely
recoverable version.

## Which versioning system owns what

| Data | Versioning and recovery |
|---|---|
| Small catalog/policy files, frozen development/golden data, fixtures and compact evidence | Git; reviewed changes are tied to commits and checked by [manifest.json](manifest.json) |
| Chroma index backup | DVC pointer [index-backup.dvc](index-backup.dvc); private GCS stores the content; restoring the live volume is a separate deliberate operation |
| Selected reranker | Existing checksum-verified private GitHub release; a local DVC candidate is prepared, pending authenticated remote publication |
| Historical FRED experiment snapshots | Local DVC candidate prepared with original bytes and a source manifest; not a prepared MS3 training corpus, and remote publication is pending |
| November 6 ERE pilot snapshot/report | Seven histories frozen locally with raw SHA256/vintage manifests; compact [reproduction evidence](../docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md) is in Git; publication and independent restore of this original bulk bundle are not recorded |
| Cloud ERE pipeline outputs | Separate snapshot/selection bundles written to the private pipeline GCS bucket; the [November 11 record](../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md#vertex-ai-pipeline-run) records a successful run and serving bundle load, not independent recovery or DVC candidate publication |
| Downloadable encoder caches, duplicated model copies, browser logs, image archives and vulnerability databases | Rebuild/download as appropriate; excluded from curated dataset publication |

**Harel's November 4 direction:** install and verify locally now; Pam completes
cloud authentication, publication and recovery later. Her
[concrete handoff](../docs/team/PAM.md#data-versioning-handoff) lists candidate
identities, required evidence and promotion steps.

The DVC pointer now describes the November 22 ERE catalog index: 1,000 series
and 1,288 chunks. The new collection was built from the previous embeddings
after verifying that all chunk IDs, documents, and metadata were unchanged.
The backup was pushed to GCS, pulled into an empty cache, checked file by file,
and restored into an isolated Chroma volume that passed readiness and exact-ID
search without reingestion. The live volume was not replaced. The October 19
backup remains accessible through its historical Git pointer.

## Check Git-versioned data

The [MS4 discussion acceptance candidate](../golden_dataset/discussions/acceptance-v1/README.md)
has a separate frozen manifest, input-only requests, proposed annotations and empty
review records. Its integrity/overlap checks run in CI without inference. Forty
synthetic cases do not establish independently reviewed labels or model accuracy;
no historical single-claim/development dataset is relabeled as held out.

From the repository root, with Python 3.10+ and Git available:

```sh
python -m unittest discover -s tests/unit -p test_data_integrity.py
python scripts/check_data_integrity.py
```

The checker discovers tracked and non-ignored data in its declared source, fixture,
experiment and milestone-evidence scopes. It fails for changed, missing,
unregistered or malformed JSON/JSONL data and duplicate manifest entries. It
checks DVC pointer **bytes**, not DVC YAML semantics, remote access or bulk contents.
It performs no writes unless `--refresh` is explicitly requested.

The catalog and frozen semantic-experiment JSONL retain their exact raw hashes,
as required by runtime compatibility and existing `.gitattributes`. Compressed
`.gz` recordings and `.zip` evidence archives use raw binary hashes. Other text
hashes normalize CRLF to LF, so Windows and Linux checkouts agree. The manifest's
`bytes` count refers to that declared hash representation; it is not always the
on-disk Windows file size. Historical raw hashes remain historical evidence.

For an intentional dataset change, review its provenance, role, split boundaries
and downstream compatibility first. Then run:

```sh
python scripts/check_data_integrity.py --refresh
git diff -- data/manifest.json
python scripts/check_data_integrity.py
```

Stage intentional file deletions before refreshing so Git's index no longer lists
the deleted file. Review and commit the data and manifest together. CI only checks;
it must never refresh labels or regenerate the manifest to make a failed check pass.
Keep the existing golden sentences/labels and frozen splits unchanged during a
test repair. Add separately identified data when expanding coverage.

## Check bulk data and remote access separately

Use the [recovery runbook](../infra/runbooks/restore.md) for pinned DVC installation,
individual Google Cloud authentication, an empty-cache download and isolated-volume
restore. Use an explicit `-r gcs`; no default remote is currently configured.
Do not put credentials in Git, Docker images, the registry or evidence reports.

On Harel's machine, the November 4 GCS check lacked Application Default Credentials
and received HTTP 401. DVC 3.67.1 still printed an in-sync message and exited zero
after the errors when no local cache was present. That message is not acceptance:
require an actual download, matching output hashes and a usable restored artifact.
Publication of the prepared DVC candidates remains assigned to Pam until access
and independent recovery succeed. This is separate from the verified local DVC
recovery and the later ERE pipeline's GCS outputs; the latter do not establish
recovery of the DVC candidates.

Current snapshots are prepared from the stopped index, selected model and historical
provider responses without modifying their originals. Do not run `dvc add artifacts`
wholesale; that folder also contains duplicated/retired/smoke models and large
diagnostic caches. Preserve historical remote objects; no garbage collection is
part of this readiness work.

MS3 argument development cases and captured Jev/FRED regression fixtures now
exist under `golden_dataset/arguments/`, dated Harel experiments and
`tests/fixtures/jev/`. The Git manifest inventories these separately from
historical MS2 data. They are not a fresh independent extraction benchmark.
The local seven-series ERE snapshot and fitted selection bundle now exist, with
raw-byte provenance and compact Git evidence. A separate cloud
snapshot → select → validate pipeline and manual bundle promotion were implemented, with the
dated cloud evidence above, and removed on November 30, 2026; ERE now fits on demand. Independent bulk recovery, publication of the
original local/DVC candidates, chronological held-out evaluation and forecasting
artifacts remain open work in the [plan](../docs/milestones/ms3/PLAN_ms3_v2.md).
