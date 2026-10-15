import json
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated
from urllib.error import HTTPError

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints

from services.rag_api.chroma_store import FredVectorStore
from services.rag_api.fred import get_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.store = FredVectorStore()  # loads the model once, at startup
    yield


app = FastAPI(title="RAG API", lifespan=lifespan)


class SearchRequest(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    top_k: int = Field(default=5, ge=1)


@app.post("/search")
def search(body: SearchRequest, request: Request) -> list[dict]:
    return request.app.state.store.search(body.query, top_k=body.top_k)


@app.get("/data/{series_id}")
def data(series_id: str, start: date, end: date) -> dict:
    try:
        return get_data(series_id, start, end)
    except HTTPError as error:
        # FRED rejects unknown series and bad date ranges with 400; pass its reason on.
        raise HTTPException(error.code, json.load(error).get("error_message")) from None
