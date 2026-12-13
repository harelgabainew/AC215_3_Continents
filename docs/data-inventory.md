# Data and model inventory

Use [data versioning and recovery](../data/README.md) for validation commands and [the restore runbook](../infra/runbooks/restore.md) for bulk artifacts. A fresh checkout has the Git inputs below. It does not reproduce personal caches, provider accounts or the deployed database.

## Active runtime inputs

| Input or result | Authority | What to check |
| --- | --- | --- |
| FRED series definitions | [Catalog and policies](../configs/README.md) | Series IDs, dates, units, frequency and catalog fingerprint |
| Retrieval index | [RAG](../services/rag_api/README.md) and [DVC pointer](../data/index-backup.dvc) | Encoder identity, chunking policy, collection readiness and a known-series lookup |
| Candidate reranker | [Training and release](../experiments/README.md) | Manifest and checkpoint hashes, effective mode and fallback status |
| Numerical evidence | [Factual verification](architecture/claim-verification-flow.md) | Observation dates, vintage, calculation, units and gaps. Chroma contains metadata. FRED supplies observations. |
| Statistical context | [ERE](../services/ere/README.md) | Report or model version, sample window, transformations and outcome |
| Saved analyses | [Owner-scoped jobs](../services/api/src/antagonist_api/jobs/README.md) | Hosted Firestore or local SQLite. [Browser history](../apps/web/README.md#request-history) links to jobs. |

## Git-versioned development and test data

- [Bundled examples](../demo/offline/README.md) exercise deterministic demonstration paths without live credentials.
- [Golden cases](../golden_dataset/README.md) and [argument cases](../golden_dataset/arguments/README.md) have explicit evaluation roles. Keep answer files outside training and production imports.
- [Discussion acceptance inputs](../golden_dataset/discussions/acceptance-v1/README.md) separate candidate labels from independent review. A complete manifest establishes file identity only.
- [Recorded provider fixtures](../tests/fixtures/jev/README.md) and [preparation evaluation inputs](../tests/fixtures/preparation-evaluation-v1/README.md) preserve regression cases.
- [Training workspaces](../experiments/README.md) contain executable build recipes and data. Keep local research runs and raw provider captures separate from registered inputs.

## Index and DVC state

The [data guide](../data/README.md) records which snapshot the pointer describes. Verify recovery in an isolated volume before relying on a backup. The current serving collection can differ from a dated snapshot. An authenticated download and a successful lookup provide different evidence.

## Integrity and remaining boundaries

Run `python scripts/check_data_integrity.py` from the root. The checker also discovers unregistered local data in its search paths. Inspect unexpected files before refreshing any manifest. Keep raw user submissions, credentials, model caches and browser state out of the repository.

[The original local inventory](../data/inventory-2026-11-04.json) and [earlier inventory notes](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/docs/data-inventory.md) preserve historical paths, measurements, recovery attempts and provenance. They describe the machines and dates on which the observations were made.
