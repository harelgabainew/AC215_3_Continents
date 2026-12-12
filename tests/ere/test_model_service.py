"""Controlled FRED transport through the real numerical service and typed API client."""
import asyncio
import json
import logging
from datetime import date

import httpx
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from antagonist_contracts.ere_model import EREModelResponse
from antagonist_ere.main import create_app


def model_service():
    rng = np.random.default_rng(915)
    dates = pd.date_range("2000-01-01", periods=240, freq="MS")
    ids = ("UNRATE", "RSAFS", "PCE", "INDPRO", "FEDFUNDS", "BUSLOANS", "MCOILWTICO")
    values = {sid: 50 + rng.normal(size=len(dates)) for sid in ids}
    y = np.zeros(len(dates))
    for i in range(1, len(y)):
        y[i] = 0.25*y[i-1] + 0.8*(values["RSAFS"][i-1]-50) - 0.7*(values["PCE"][i-1]-50) + rng.normal(scale=0.15)
    values["UNRATE"] = 50+y
    def fred(request):
        sid = request.url.params["series_id"]
        observations = [{"date":day.date().isoformat(),"value":str(value),
            "realtime_start":"2020-01-02","realtime_end":"2020-01-02"}
            for day,value in zip(dates,values[sid],strict=True)]
        return httpx.Response(200,json={"realtime_start":"2020-01-02","realtime_end":"2020-01-02",
            "offset":0,"count":len(observations),"observations":observations})
    return create_app(artifact_dir="",fred_api_key="fixture-key",
        fred_transport=httpx.MockTransport(fred),today=lambda:date(2020,1,2)), values

""" Integration test: It sends two predictors through the real ERE API route using simulated FRED data. Lines 42–45 verify that the fit completes, retains both predictors, and recovers their expected positive and negative signs."""
def test_actual_joint_fit_traverses_client_and_versioned_response(caplog):
    app, values = model_service()
    caplog.set_level(logging.INFO, logger="antagonist_ere.model")
    request = {"target":"UNRATE","predictors":["RSAFS","PCE"]}
    client = TestClient(app)
    result = EREModelResponse.model_validate(client.post("/api/v3/relationships/analyze",json=request).json())
    assert result.status == "completed", result
    assert [x.relevant for x in result.result.explanatory] == [True,True]
    assert [x.direction for x in result.result.explanatory] == ["positive","negative"]
    assert result.result.sample.observations == 234
    report = json.loads(result.result.diagnostics.report_json)
    assert report["aggregation_policy"] == "metadata-period-aggregation-1"
    assert report["series"]["predictor_2"]["units"] == "Billions of Dollars"
    event = [r for r in caplog.records if r.message == "ere_model_completed"][-1]
    assert event.route == "v3" and event.fit_ms >= 0 and len(event.input_sha256) == 64
    # Fresh bad data cannot reuse a prior successful fit; factual work is elsewhere.
    values["PCE"].fill(50)
    second = EREModelResponse.model_validate(client.post("/api/v3/relationships/analyze",json=request).json())
    assert second.result is None and second.code == "constant_series"


def test_capability_and_refusal_never_claim_a_fit():
    with TestClient(create_app(artifact_dir="",fred_api_key="")) as client:
        assert client.get("/api/v3/ready").status_code == 503
        response=client.post("/api/v3/relationships/analyze",json={"target":"UNRATE","predictors":["PCE"]})
        assert response.status_code == 503
        assert EREModelResponse.model_validate(response.json()).result is None
    app,_=model_service()
    with TestClient(app) as client:
        assert client.get("/api/v3/ready").json()["schema_version"] == "ere-service-3.0"
        assert client.get("/api/v2/ready").status_code == 200
        assert client.get("/api/v1/ready").status_code == 503
        assert client.post("/api/v3/relationships/analyze",json={"target":"UNRATE","predictors":["UNRATE"]}).status_code == 422
        response=client.post("/api/v3/relationships/analyze",json={"target":"DGS10","predictors":["PCE"]})
        assert response.json()["status"] == "unsupported"
        assert response.headers["cache-control"] == "no-store"


def test_model_acquisition_timeout_is_typed(monkeypatch):
    monkeypatch.setenv("ERE_ACQUISITION_TIMEOUT_SECONDS","0.01")
    async def stalled(_):
        await asyncio.sleep(10)
    app=create_app(artifact_dir="",fred_api_key="fixture-key",fred_transport=httpx.MockTransport(stalled))
    with TestClient(app) as client:
        response=client.post("/api/v3/relationships/analyze",json={"target":"UNRATE","predictors":["PCE"]})
        assert response.status_code==504 and response.json()["code"]=="acquisition_timeout"
