from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field, StringConstraints

from data.metadata_ingestion.chroma_store import FredVectorStore


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.store = FredVectorStore()  # loads the model once, at startup
    yield


app = FastAPI(title="FRED series search", lifespan=lifespan)


class SearchRequest(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    top_k: int = Field(default=5, ge=1)


@app.post("/search")
def search(body: SearchRequest, request: Request) -> list[dict]:
    results = request.app.state.store.search(body.query, top_k=body.top_k)
    return [
        {"id": series_id, "document": document, "metadata": metadata, "distance": distance}
        for series_id, document, metadata, distance in zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        )
    ]
