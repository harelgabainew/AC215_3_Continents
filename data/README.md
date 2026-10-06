# data — versioned data products

> **TODO — Milestone 2** · Owner: Martin · Runtime/storage: Pam · Guide §6.2–6.4 · D06

Small manifests and the exploratory code/notebook below are tracked here. Bulk content is git-ignored and gets restored from approved storage (D06).

| Subdirectory | Tracked? | Contents |
|---|---|---|
| `manifests/` | yes | Snapshot and index manifests (references, hashes, counts) |
| `raw/` | no | Raw provider responses |
| `processed/` | no | Normalized metadata/observations |
| `chroma/` | no | Local Chroma persistence |
| `metadata_ingestion/` | yes, source only | FRED popularity discovery, metadata retrieval, and an unexecuted exploration notebook |

Start with [metadata_ingestion](metadata_ingestion/README.md) to explore the 50 most
popular FRED series. Keep credentials and executed provider outputs out of git.

The location of the labeled claim dataset (the third data product) depends on D05/D06; record it here once decided. Do not commit provider data before the source-use review (REQ-DAT-007).
