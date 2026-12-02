import logging
import os
from contextlib import asynccontextmanager
from time import perf_counter
from typing import Annotated

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from services.rag_api.catalog import FINGERPRINT, IDS
from services.rag_api.chroma_store import COLLECTION, REVISION, FredVectorStore
from services.rag_api.chunking import DOCUMENT_VERSION, EXPECTED_IDS
from services.rag_api.logger import (
    add_request_logging,
    elapsed_ms,
    setup_logging,
    text_fields,
)
from services.rag_api.reranker import CandidateReranker
from services.rag_api.reranker_release import (
    ReleaseLoader,
    parse_invokers,
    verified_caller,
)

setup_logging("rag_api")
LOGGER = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    started = perf_counter()
    app.state.store = FredVectorStore()  # loads the model once, at startup
    app.state.reranker = CandidateReranker.from_env(REVISION)
    # Off unless RERANKER_RELEASE_URI is set and reranking is on. One synchronous
    # check before the port opens, so an instance started from zero serves the
    # current release; any failure keeps the baked model (or none). No poll.
    app.state.release_loader = ReleaseLoader.from_env(app.state.reranker, REVISION)
    if app.state.release_loader is not None:
        app.state.release_loader.refresh()
    app.state.refresh_invokers = parse_invokers(os.getenv("RERANKER_REFRESH_INVOKERS"))
    LOGGER.info(
        "startup_completed",
        extra={
            "collection": COLLECTION,
            "chunk_count": app.state.store.collection.count(),
            "embedding_revision": REVISION,
            "reranker": app.state.reranker.status(),
            "duration_ms": elapsed_ms(started),
        },
    )
    yield


app = FastAPI(title="RAG API", lifespan=lifespan)
add_request_logging(app, frozenset({"/ready"}))


class SearchRequest(BaseModel):
    query: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8000)
    ]
    top_k: int = Field(default=5, ge=1, le=20)
    semantic_only: bool = False


@app.get("/ready")
def ready(request: Request):
    store = request.app.state.store
    records = store.collection.get(include=[])
    found = set(records["ids"])
    if found != EXPECTED_IDS:
        LOGGER.warning(
            "index_incomplete",
            extra={
                "expected_chunks": len(EXPECTED_IDS),
                "missing_chunks": len(EXPECTED_IDS - found),
                "unexpected_chunks": len(found - EXPECTED_IDS),
            },
        )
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
    started = perf_counter()
    results = (
        store.semantic_search(body.query, top_k=body.top_k)
        if body.semantic_only
        else store.search(body.query, top_k=body.top_k)
    )
    retrieval_ms = elapsed_ms(started)
    reranked = perf_counter()
    results = request.app.state.reranker.apply(
        body.query, results, semantic_only=body.semantic_only
    )
    LOGGER.info(
        "search_completed",
        extra={
            **text_fields("query", body.query),
            "top_k": body.top_k,
            "semantic_only": body.semantic_only,
            "results": [
                {
                    "id": row["id"],
                    "match_type": row["match_type"],
                    "distance": round(row["distance"], 4),
                }
                for row in results
            ],
            "retrieval_ms": retrieval_ms,
            "rerank_ms": elapsed_ms(reranked),
        },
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


NOT_CONFIGURED = {"detail": "Reranker releases are not configured."}
NOT_ALLOWED = {"detail": "Caller is not allowed to refresh the reranker."}


@app.post("/internal/reranker/refresh")
def refresh_reranker(request: Request):
    """Check the release pointer now; for the release pipeline after it publishes.

    Sync route: it runs in the threadpool, inside the request, so Cloud Run
    allocates CPU for the download. Any request body is ignored. Reaches only
    the instance that serves this request.
    """
    loader = request.app.state.release_loader
    invokers = request.app.state.refresh_invokers
    if loader is None or not invokers:
        return JSONResponse(status_code=404, content=NOT_CONFIGURED)
    caller = verified_caller(request.headers, invokers)
    if caller is None:
        return JSONResponse(status_code=403, content=NOT_ALLOWED)
    LOGGER.info("reranker_refresh_requested", extra={"caller": caller})
    changed = loader.refresh()
    release = request.app.state.reranker.status()["release"]
    LOGGER.info(
        "reranker_refresh_completed",
        extra={
            "caller": caller,
            "changed": changed,
            "model_version": release["model_version"],
            "error_type": release["error_type"],
        },
    )
    return {"changed": changed, "release": release}
