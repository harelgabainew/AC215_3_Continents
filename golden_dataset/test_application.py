# Golden sentences through the real pipeline with recorded FRED.
"""Repeatable raw-text application regression. Recorded FRED transport, real pipeline.

Run: uv run --project services/api --locked python -m pytest golden_dataset/test_application.py
Live: python -m scripts.evaluate_golden --output golden_dataset/results/<new-name>.json
Only the unchanged sentence is submitted. IDs and labels are scoring references.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for directory in (ROOT, ROOT / "services/api/src", ROOT / "ml/src", ROOT / "packages/contracts/src"):
    sys.path.insert(0, str(directory))

import httpx
import pytest
from fastapi.testclient import TestClient

from antagonist_api.main import create_app
from antagonist_api.observations import ObservationClient
from antagonist_ml.catalog import CATALOG
from scripts.evaluate_golden import prediction
from tests.conftest import (
    release_completed_test_cycles as release_completed_test_cycles,
)
from tests.reference.analysis_pipeline import AnalysisPipeline

HERE = Path(__file__).resolve().parent
CASES = [json.loads(line) for line in (HERE / "golden_claims.jsonl").read_text().splitlines() if line.strip()]
SNAPSHOT = json.loads((HERE / "evidence/grounding-observations-2026-10-18.json").read_text())
POINTS = {(o["series_id"], o["date"]): o for o in SNAPSHOT["observations"]}


@pytest.fixture
def application(monkeypatch):
    def search(url, *, json, **kwargs):
        sid = json["query"]
        rows = []
        if sid in CATALOG["series"]:
            meta = CATALOG["series"][sid]
            rows = [{"id": sid, "chunk_id": sid + "#0", "distance": 0,
                     "match_type": "exact_id", "embedding_revision": CATALOG["embedding_revision"],
                     "catalog_fingerprint": CATALOG["fingerprint"], "document_version": CATALOG["document_version"],
                     "metadata": {k: meta[k] for k in ("title", "units", "frequency", "seasonal_adjustment")}}]
        # Raw-text retrieval is deliberately empty: only IDs independently resolved
        # by production rules receive catalog records. No target IDs come from gold checks.
        return httpx.Response(200, json=rows, request=httpx.Request("POST", url))

    def observations(url, *, params, **kwargs):
        rows = []
        for (sid, day), point in POINTS.items():
            if sid == params["series_id"] and params["observation_start"] <= day <= params["observation_end"]:
                rows.append({"date": day, "value": point["value"] if point["value"] is not None else ".",
                             "realtime_start": point["realtime_start"], "realtime_end": point["realtime_start"]})
        realtime = next(iter(POINTS.values()))["realtime_start"]
        body = {"units": "lin", "count": len(rows), "observations": rows,
                "realtime_start": realtime, "realtime_end": realtime}
        return httpx.Response(200, json=body, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "post", search)
    monkeypatch.setattr("antagonist_api.observations.observation_get", observations)
    return TestClient(create_app(AnalysisPipeline(observations=ObservationClient(api_key="offline-test"))))


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_original_golden_sentence(application, case):
    response = application.post("/api/v1/analyze", json={"text": case["claim"], "reference_date": "2026-10-18", "time_zone": "UTC"})
    assert response.status_code == 200
    predicted, result = prediction(response.json(), case["claim"])
    if case["label"] == "OUT_OF_SCOPE":
        # Unknown wording is not evidence of catalog absence. Keep the gap explicit.
        assert predicted == "ABSTAIN"
    else:
        assert predicted == case["label"], (predicted, result["reasons"], result["claim"])
    if result["calculation"]:
        assert set(result["calculation"]["evidence_ids"]) <= {o["observation_id"] for o in result["observations"]}


@pytest.mark.parametrize("text", [
    "Unemployment increased from May 2024 to June 2024 because of the president.",
    "The U.S. youth unemployment rate increased from May 2024 to June 2024.",
    "The first estimate of UNRATE increased from May 2024 to June 2024.",
    "UNRATE increased every month from May 2024 to June 2024.",
    "Unemployment was not higher in June 2024 than in May 2024.",
    "France's unemployment rate was higher in June 2024 than in May 2024.",
    "New Zealand's unemployment rate was higher in June 2024 than in May 2024.",
])
def test_unsupported_meaning_is_not_discarded(application, text):
    response = application.post("/api/v1/analyze", json={"text": text})
    assert response.status_code == 200
    result = response.json()["claim_results"][0]
    assert result["claim"]["unresolved_fields"]
    assert not result["observations"]
    assert result["verdict"] is None


def test_recorded_evidence_is_real_and_label_free():
    assert SNAPSHOT["source"].startswith("Real FRED observations")
    assert all(o["source_url"].startswith("https://fred.stlouisfed.org/series/") for o in POINTS.values())
    assert all("label" not in o and "claim_id" not in o for o in POINTS.values())
