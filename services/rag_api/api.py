from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from services.rag_api.chroma_store import FredVectorStore, REVISION
from services.rag_api.catalog import IDS, FINGERPRINT
from services.rag_api.chunking import EXPECTED_IDS, DOCUMENT_VERSION
from services.rag_api.reranker import ShadowReranker


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.store = FredVectorStore()  # loads the model once, at startup
    app.state.reranker = ShadowReranker.from_env(REVISION)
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
    if set(records["ids"]) != EXPECTED_IDS:
        return JSONResponse(
            status_code=503,
            content={
                "ready": False,
                "reason": "Ingest the complete pinned metadata catalog before starting real analysis.",
            },
        )
    return {
        "ready": True,
        "count": len(IDS),
        "chunk_count": store.collection.count(),
        "document_version": DOCUMENT_VERSION,
        "embedding_revision": REVISION,
        "catalog_fingerprint": FINGERPRINT,
        "reranker": request.app.state.reranker.status(),
    }


@app.post("/search")
def search(body: SearchRequest, request: Request) -> list[dict]:
    store = request.app.state.store
    results = (
        store.semantic_search(body.query, top_k=body.top_k)
        if body.semantic_only
        else store.search(body.query, top_k=body.top_k)
    )
    request.app.state.reranker.observe(
        body.query, results, semantic_only=body.semantic_only
    )
    return [
        {
            **record,
            "embedding_revision": REVISION,
            "catalog_fingerprint": FINGERPRINT,
            "document_version": DOCUMENT_VERSION,
        }
        for record in results
    ]
