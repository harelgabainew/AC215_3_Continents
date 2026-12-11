# RAG logs never include the query text.
import hashlib
import io
import json
import logging
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient

from services.rag_api import ingest
from services.rag_api.api import app
from services.rag_api.chroma_store import make_client
from services.rag_api.chunking import EXPECTED_IDS
from services.rag_api.logger import REQUEST_ID_HEADER, SafeJsonFormatter

QUERY = "US unemployment rate"


@pytest.fixture
def logs():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(
        SafeJsonFormatter("%(levelname)s %(name)s %(message)s", service="rag_api")
    )
    root = logging.getLogger()
    level = root.level
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    yield stream
    root.removeHandler(handler)
    root.setLevel(level)


def lines(stream, message):
    parsed = [json.loads(line) for line in stream.getvalue().splitlines()]
    return [line for line in parsed if line["message"] == message]


@pytest.fixture
def client():
    with (
        patch.dict("os.environ", {"RERANKER_MODE": "off"}),
        patch("services.rag_api.api.FredVectorStore") as factory,
    ):
        store = factory.return_value
        store.collection.count.return_value = len(EXPECTED_IDS)
        store.collection.get.return_value = {"ids": list(EXPECTED_IDS)}
        store.search.return_value = [
            {
                "id": "UNRATE",
                "chunk_id": "UNRATE#0",
                "document": "title: Unemployment Rate",
                "metadata": {"title": "Unemployment Rate"},
                "distance": 0.123456,
                "match_type": "semantic",
            }
        ]
        with TestClient(app) as test_client:
            yield test_client, store


def test_startup_reports_collection_and_reranker(logs, client):
    [started] = lines(logs, "startup_completed")
    assert started["service"] == "rag_api"
    assert started["chunk_count"] == len(EXPECTED_IDS)
    assert started["reranker"]["mode"] == "off"


def test_search_logs_results_and_timings_without_query_text(logs, client):
    test_client, _ = client
    response = test_client.post(
        "/search", json={"query": QUERY}, headers={REQUEST_ID_HEADER: "req-7"}
    )
    assert response.headers[REQUEST_ID_HEADER] == "req-7"
    [search] = lines(logs, "search_completed")
    assert search["correlation_id"] == "req-7"
    assert search["query_sha256"] == hashlib.sha256(QUERY.encode()).hexdigest()
    assert search["query_chars"] == len(QUERY)
    assert search["results"] == [
        {"id": "UNRATE", "match_type": "semantic", "distance": 0.1235}
    ]
    assert {"retrieval_ms", "rerank_ms"} <= search.keys()
    assert lines(logs, "request_completed")[0]["levelname"] == "INFO"
    assert QUERY not in logs.getvalue()


def test_ready_probe_is_quiet_until_the_index_is_incomplete(logs, client):
    test_client, store = client
    test_client.get("/ready")
    assert lines(logs, "request_completed")[-1]["levelname"] == "DEBUG"
    store.collection.get.return_value = {"ids": []}
    assert test_client.get("/ready").status_code == 503
    [incomplete] = lines(logs, "index_incomplete")
    assert incomplete["missing_chunks"] == len(EXPECTED_IDS)
    assert lines(logs, "request_completed")[-1]["levelname"] == "ERROR"


def test_chroma_client_logs_mode_without_full_url(logs):
    with patch("services.rag_api.chroma_store.chromadb.HttpClient"):
        make_client("unused", "https://chroma.example.com:8443")
    [client_line] = lines(logs, "chroma_client")
    assert client_line["mode"] == "server"
    assert (client_line["host"], client_line["port"], client_line["ssl"]) == (
        "chroma.example.com",
        8443,
        True,
    )


def test_ingest_reuse_is_logged(logs, monkeypatch):
    store = Mock()
    store.collection.get.return_value = {"ids": list(EXPECTED_IDS)}
    monkeypatch.setattr(ingest, "FredVectorStore", lambda: store)
    ingest.main()
    [reused] = lines(logs, "ingest_reused")
    assert reused["chunks"] == len(EXPECTED_IDS)
