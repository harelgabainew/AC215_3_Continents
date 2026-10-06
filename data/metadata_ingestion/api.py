from contextlib import asynccontextmanager
from typing import Annotated, AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints

from data.metadata_ingestion.chroma_store import FredVectorStore


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.store = FredVectorStore()
    yield


app = FastAPI(title="FRED series search", lifespan=lifespan)


class SearchRequest(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    top_k: int = Field(default=5, ge=1)


@app.post("/search")
def search(body: SearchRequest, request: Request) -> list[dict[str, object]]:
    store: FredVectorStore = request.app.state.store
    count = store.collection.count()
    if count == 0:
        return []

    results = store.search(body.query, top_k=min(body.top_k, count))
    documents = results["documents"]
    metadatas = results["metadatas"]
    distances = results["distances"]
    if documents is None or metadatas is None or distances is None:
        raise RuntimeError("Chroma search response is missing requested fields.")

    return [
        {"id": series_id, "document": document, "metadata": metadata, "distance": distance}
        for series_id, document, metadata, distance in zip(
            results["ids"][0], documents[0], metadatas[0], distances[0], strict=True
        )
    ]


@app.get("/series/{series_id}")
def get_series(series_id: str, request: Request) -> dict[str, object]:
    store: FredVectorStore = request.app.state.store
    record = store.collection.get(ids=[series_id], include=["documents", "metadatas"])
    if not record["ids"]:
        raise HTTPException(status_code=404, detail="Series not found.")

    documents = record["documents"]
    metadatas = record["metadatas"]
    if documents is None or metadatas is None:
        raise RuntimeError("Chroma lookup response is missing requested fields.")

    return {
        "id": record["ids"][0],
        "document": documents[0],
        "metadata": metadatas[0],
    }
