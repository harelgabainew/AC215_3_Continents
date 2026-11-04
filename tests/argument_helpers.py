"""Recorded external dependencies; production extraction/compiler/verifier run normally."""

from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import gzip
import json
import httpx
from antagonist_contracts import SeriesCandidate
from antagonist_api.orchestration.argument_pipeline import ArgumentPipeline
from antagonist_api.observations import ObservationClient

FIXTURES = Path(__file__).parent / "fixtures/jev"
RECORDINGS = json.loads(gzip.decompress((FIXTURES / "recordings.json.gz").read_bytes()))
FRED = json.loads(gzip.decompress((FIXTURES / "fred.json.gz").read_bytes()))["calls"]
NOW = datetime(2026, 11, 4, 18, tzinfo=timezone.utc)


class RecordedProvider:
    def __init__(self, case):
        graph = RECORDINGS["graphs"][case]
        self.stages = deepcopy(graph["stages"])
        for node in graph["prediction"]["statements"]:
            row = RECORDINGS["schemas"].get(case + ":" + node["id"])
            if row:
                self.stages.extend(row["stages"])
        self.used = []

    @contextmanager
    def session(self):
        yield self

    def __call__(self, request, stage):
        assert self.stages, stage
        recorded = self.stages.pop(0)
        assert recorded["stage"].removeprefix("targeted_") == stage
        # Every semantic choice and its prompt must match the frozen selected protocol.
        assert request["questions"] == recorded["request"]["questions"], stage
        self.used.append(stage)
        return deepcopy(recorded["response"])


class RecordedRetrieval:
    def __init__(self, case):
        self.rows = [
            row
            for key, row in RECORDINGS["schemas"].items()
            if key.startswith(case + ":") and row["candidates"]
        ]

    def retrieve(self, query, top_k=10):
        row = self.rows.pop(0)
        assert query == row["context"]["query"]
        return [SeriesCandidate.model_validate(c) for c in row["candidates"]]


def fred_get(url, *, params, **kwargs):
    assert url == "https://api.stlouisfed.org/fred/series/observations"
    item = next(
        x
        for x in FRED
        if all(
            x["params"].get(k) == params.get(k)
            for k in ["series_id", "observation_start", "observation_end"]
        )
    )
    return httpx.Response(
        item["status_code"], json=item["body"], request=httpx.Request("GET", url)
    )


def replay_pipeline(case, monkeypatch):
    monkeypatch.setattr("antagonist_api.observations.httpx.get", fred_get)
    provider = RecordedProvider(case)
    pipeline = ArgumentPipeline(
        retriever=RecordedRetrieval(case),
        provider=provider,
        observations=ObservationClient("test-only", vintage="2026-11-04"),
    )
    return pipeline, provider
