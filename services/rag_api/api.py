from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from services.rag_api.chroma_store import FredVectorStore, REVISION
from services.rag_api.catalog import IDS, FINGERPRINT


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.store = FredVectorStore()  # loads the model once, at startup
    yield


app = FastAPI(title="RAG API", lifespan=lifespan)


class SearchRequest(BaseModel):
    query: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8000)
    ]
    top_k: int = Field(default=5, ge=1, le=20)
    semantic_only: bool = False


class EmbedRequest(BaseModel):
    texts: list[
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8000)
        ]
    ] = Field(min_length=1, max_length=32)


@app.post("/embed")
def embed(body: EmbedRequest, request: Request):
    """Reuse the pinned encoder for the small classifier's training and inference."""
    vectors = request.app.state.store.model.encode_query(
        body.texts, normalize_embeddings=True, show_progress_bar=False
    )
    return {
        "embeddings": vectors.tolist(),
        "embedding_revision": REVISION,
        "feature_version": "normalized-query-subject-v1",
        "catalog_fingerprint": FINGERPRINT,
    }


@app.get("/ready")
def ready(request: Request):
    store = request.app.state.store
    records = store.collection.get(include=[])
    if set(records["ids"]) != IDS:
        return JSONResponse(
            status_code=503,
            content={
                "ready": False,
                "reason": "Ingest the complete pinned metadata catalog before starting real analysis.",
            },
        )
    return {
        "ready": True,
        "count": store.collection.count(),
        "embedding_revision": REVISION,
        "catalog_fingerprint": FINGERPRINT,
    }


@app.post("/search")
def search(body: SearchRequest, request: Request) -> list[dict]:
    store = request.app.state.store
    results = (
        store.semantic_search(body.query, top_k=body.top_k)
        if body.semantic_only
        else store.search(body.query, top_k=body.top_k)
    )
    return [
        {
            "id": series_id,
            "document": document,
            "metadata": metadata,
            "distance": distance,
            "embedding_revision": REVISION,
            "catalog_fingerprint": FINGERPRINT,
            "match_type": results.get(
                "match_types",
                [[results.get("match_type", "semantic")] * len(results["ids"][0])],
            )[0][i],
        }
        for i, (series_id, document, metadata, distance) in enumerate(
            zip(
                results["ids"][0],
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            )
        )
    ]
