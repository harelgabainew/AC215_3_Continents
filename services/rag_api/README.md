# Metadata retrieval

The pinned `configs/fred_catalog.json` contains metadata for 1,000 popular FRED
series. Explicit `scripts/refresh_fred_catalog.py` refreshes it using a FRED key;
startup does not call FRED or fetch numerical observations.

Compose runs `python -m services.rag_api.ingest`, then starts this API. Ingestion
embeds metadata in batches of 32 and resumes an incomplete initial index.
A complete index is reused without writes. The collection name includes the
metadata content hash; earlier collections are retained in the same volume.

`GET /ready` checks the complete catalog ID set. `POST /search` returns records
with ID, document, metadata, distance, embedding revision, catalog fingerprint
and match type:

- Explicit catalog ID: exact index lookup.
- Reviewed metric name: priority candidate plus semantic neighbors.
- Other text: Martin's cosine embedding search.

Exact-ID and alias scores are rule markers, not semantic distances or
probabilities. The main API checks metadata and revision compatibility before
using a candidate.

From the repository root:

```powershell
docker compose up --build -d
docker compose --profile test run --build --rm rag-tests
```

Volumes: `the-antagonist_chroma` for metadata/documents/embeddings,
`the-antagonist_hf-cache` for model files. Search and ingestion need no API key;
only explicit metadata refresh and live numerical analysis need it.

The exploration notebook remains available; its local database is separate from
the Docker volume. A manually changed catalog requires new generated examples,
reviewed semantic checks and a rebuilt image. See the
[root quickstart](../../README.md) and [validation report](../../docs/milestones/ms2/fred-1000-expansion.md).
