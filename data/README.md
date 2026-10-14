# data — FRED metadata index

> **TODO — Milestone 2** · Owner: Martin · Runtime/storage: Pam · D06, D14

FRED **metadata** is fetched, cleaned in memory, embedded, and written straight into Chroma. Nothing else is saved: there are no raw downloads, normalized files, or manifest folders. Observations are fetched from FRED at analysis time and never stored ([D14](../docs/decisions/D14-metadata-only-ingestion.md)).

| Subdirectory | Tracked? | Contents |
|---|---|---|
| `chroma/` | no | Local Chroma database: the only persisted data |

The code that fills and searches it lives in [services/rag_api](../services/rag_api/README.md). To rebuild the index, run its notebook again: it downloads the metadata and upserts it by series ID. Keep credentials and notebook outputs out of git.

The location of the labeled claim dataset depends on D05/D06; record it here once decided. Do not commit provider data before the source-use review (REQ-DAT-007).
