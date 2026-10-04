# data — versioned data products

> **TODO — Milestone 2** · Owner: Martin · Runtime/storage: Pam · Guide §6.2–6.4 · D06

Only small manifests are tracked here. Bulk content is git-ignored and gets restored from approved storage (D06).

| Subdirectory | Tracked? | Contents |
|---|---|---|
| `manifests/` | yes | Snapshot and index manifests (references, hashes, counts) |
| `raw/` | no | Raw provider responses |
| `processed/` | no | Normalized metadata/observations |
| `chroma/` | no | Local Chroma persistence |

The location of the labeled claim dataset (the third data product) depends on D05/D06; record it here once decided. Do not commit provider data before the source-use review (REQ-DAT-007).
