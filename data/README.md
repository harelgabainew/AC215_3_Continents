# Data versions and recovery

Use the [data inventory](../docs/data-inventory.md) for the purpose of each input and the [historical snapshot](inventory-2026-11-04.json) for original machine-specific observations.

## Which versioning system owns what

| Material | Version and recovery |
| --- | --- |
| Catalog, policies, evaluation data, fixtures and compact evidence | Git and [the integrity manifest](manifest.json) |
| Chroma backup | [DVC pointer](index-backup.dvc) with private GCS content. Test the restored volume independently. |
| Reranker | [Training and publication](../experiments/README.md) produce a versioned release with a manifest. [Local model files](../artifacts/README.md) are separate. |
| ERE inputs | [Offline pilot](../ml/README.md#offline-ere-pilot) and [pipeline bundles](../services/ere/vertexpipeline/README.md) preserve their respective samples and settings. Live requests can have different vintages. |
| Saved user analyses | Private job storage. Do not add submitted content to the data manifest. |

### Recorded index recovery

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

Verify the resulting files and a real lookup. Earlier [recovery attempts and handoffs](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/data/README.md) include a DVC command that reported success despite a failed remote request. Do not use exit status as the only evidence of successful recovery.
