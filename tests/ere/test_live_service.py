# ERE on-demand fitting with fake FRED data.
"""End-to-end on-demand fitting with a synthetic FRED transport."""

import asyncio
from collections import Counter
from datetime import date

import httpx
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from antagonist_ere.live import (
    DEFAULT_ACQUISITION_SECONDS,
    MAX_ACQUISITION_SECONDS,
    acquisition_timeout_from_env,
)
from antagonist_ere.main import create_app
from antagonist_ml.ere.errors import EREDataError
from antagonist_ml.ere.live import Variable, _aggregate, complete_window, fit_histories


def test_repeated_requests_fetch_and_refit_a_different_pair():
    rng = np.random.default_rng(815)
    periods = pd.date_range("2000-01-01", periods=120, freq="MS")
    series_ids = ("UNRATE", "RSAFS", "INDPRO", "FEDFUNDS", "BUSLOANS", "MCOILWTICO")
    values = {sid: 50 + rng.normal(size=len(periods)) for sid in series_ids}
    response = np.zeros(len(periods))
    for i in range(1, len(periods)):
        response[i] = 0.25 * response[i - 1] + 0.8 * (values["RSAFS"][i - 1] - 50) + rng.normal(scale=0.25)
    values["UNRATE"] = 50 + response
    calls = Counter()

    def fred(request):
        sid = request.url.params["series_id"]
        calls[sid] += 1
        assert request.url.params["realtime_start"] == request.url.params["realtime_end"] == "2010-01-02"
        assert request.url.params["observation_start"] == "2000-01-01"
        assert request.url.params["observation_end"] == "2009-12-31"
        observations = [
            {"date": day.date().isoformat(), "value": str(value),
             "realtime_start": "2010-01-02", "realtime_end": "2010-01-02"}
            for day, value in zip(periods, values[sid], strict=True)
        ]
        return httpx.Response(200, json={
            "realtime_start": "2010-01-02", "realtime_end": "2010-01-02",
            "offset": 0, "count": len(observations), "observations": observations,
        })

    with TestClient(create_app(artifact_dir="", fred_api_key="fixture-key",
                               fred_transport=httpx.MockTransport(fred), today=lambda: date(2010, 1, 2))) as client:
        assert client.get("/api/v2/ready").status_code == 200
        assert client.get("/api/v1/ready").status_code == 503
        payload = {"target": "UNRATE", "predictor": "RSAFS"}
        first = client.post("/api/v2/relationships/analyze", json=payload)
        assert first.status_code == 200
        result = first.json()["result"]
        assert first.headers["cache-control"] == "no-store"
        assert result["claim_predictor_retained"] is True
        assert result["sample"]["nobs"] == 114
        assert result["frequency"] == "MS"
        assert result["causal_status"] == "not_established"
        assert [row["series_id"] for row in result["variables"]] == list(series_ids)
        # A constant fresh predictor fails the fit, proving the report is not reused.
        values["RSAFS"].fill(50)
        second = client.post("/api/v2/relationships/analyze", json=payload)
        assert second.json()["code"] == "constant_series"
        assert second.json()["result"] is None
        assert calls == Counter(dict.fromkeys(series_ids, 2))


def test_aggregation_sums_flows_and_takes_latest_stock_on_quarterly_calendar():
    rows = [
        {"date": day.date().isoformat(), "value": str(i)}
        for i, day in enumerate(pd.date_range("2000-01-01", periods=7, freq="MS"), 1)
    ]
    flow = _aggregate(rows, Variable("INDPRO", "M", "flow"), "QS")
    stock = _aggregate(rows, Variable("FEDFUNDS", "M", "stock"), "QS")
    assert flow.iloc[:2].tolist() == [6, 15]
    assert stock.iloc[:2].tolist() == [3, 6]
    assert pd.isna(flow.iloc[2]) and pd.isna(stock.iloc[2])


def test_quarterly_fit_does_not_compress_an_interior_gap():
    rows = [
        {"date": day.date().isoformat(), "value": str(i)}
        for i, day in enumerate(pd.date_range("2000-01-01", periods=72, freq="QS"), 1)
    ]
    variables = {"target": Variable("A", "Q", "flow"), "predictor": Variable("B", "Q", "stock")}
    with pytest.raises(EREDataError) as exc:
        fit_histories({"target": rows, "predictor": rows[:25] + rows[26:]}, variables, frequency="QS")
    assert exc.value.code == "missing_data"


def test_quarterly_fit_uses_quarterly_lags_with_monthly_inputs():
    rng = np.random.default_rng(332)
    quarters = pd.date_range("2000-01-01", periods=96, freq="QS")
    months = pd.date_range("2000-01-01", periods=3 * len(quarters), freq="MS")
    flow = rng.normal(size=len(months))
    quarterly_flow = flow.reshape(-1, 3).sum(axis=1)
    outcome = rng.normal(scale=0.2, size=len(quarters))
    outcome[1:] += quarterly_flow[:-1]

    def history(dates, values):
        return [{"date": day.date().isoformat(), "value": str(value)}
                for day, value in zip(dates, values, strict=True)]

    report = fit_histories(
        {"target": history(quarters, 50 + outcome), "predictor": history(months, 50 + flow)},
        {"target": Variable("GDP", "Q", "flow"), "predictor": Variable("INDPRO", "M", "flow")},
        frequency="QS",
    )
    assert report["sample"]["start"] == "2001-07-01"
    assert report["sample"]["nobs"] == 90
    assert report["selected_lags"] == 1
    assert report["claim_predictor_retained"]


def test_annual_window_can_cover_enough_periods_without_including_a_partial_year():
    start, end = complete_window(date(1946, 6, 1), None, date(2026, 11, 22), "YS")
    assert (start, end) == (date(1947, 1, 1), date(2025, 12, 31))


def test_unsupported_pair_is_refused_before_fetching():
    def no_fetch(_request):
        pytest.fail("An unsupported pair should not call FRED")

    with TestClient(create_app(artifact_dir="", fred_api_key="fixture-key",
                               fred_transport=httpx.MockTransport(no_fetch))) as client:
        response = client.post("/api/v2/relationships/analyze", json={"target": "DGS10", "predictor": "DGS2"})
    assert response.json()["code"] == "unsupported_model_frequency"


@pytest.mark.parametrize(("raw", "expected"), [(None, 8), ("", 8), (" ", 8), ("25", 25.0), ("0.5", 0.5)])
def test_acquisition_timeout_defaults_when_blank_and_parses_seconds(raw, expected):
    assert DEFAULT_ACQUISITION_SECONDS == 8
    assert acquisition_timeout_from_env(raw) == expected


@pytest.mark.parametrize("raw", ["0", "-1", str(MAX_ACQUISITION_SECONDS + 1), "nan", "inf", "slow"])
def test_acquisition_timeout_rejects_invalid_values(raw):
    with pytest.raises(ValueError, match="ERE_ACQUISITION_TIMEOUT_SECONDS"):
        acquisition_timeout_from_env(raw)


def test_invalid_acquisition_timeout_fails_at_startup(monkeypatch):
    monkeypatch.setenv("ERE_ACQUISITION_TIMEOUT_SECONDS", "slow")
    with pytest.raises(ValueError, match="ERE_ACQUISITION_TIMEOUT_SECONDS"):
        create_app(artifact_dir="", fred_api_key="fixture-key")


def test_configured_acquisition_timeout_bounds_a_slow_fred(monkeypatch):
    monkeypatch.setenv("ERE_ACQUISITION_TIMEOUT_SECONDS", "0.05")

    async def stalled(_request):
        await asyncio.sleep(5)
        pytest.fail("The acquisition budget should have expired first")

    with TestClient(create_app(artifact_dir="", fred_api_key="fixture-key",
                               fred_transport=httpx.MockTransport(stalled),
                               today=lambda: date(2010, 1, 2))) as client:
        response = client.post("/api/v2/relationships/analyze", json={"target": "UNRATE", "predictor": "CPIAUCSL"})
    assert response.status_code == 504
    assert response.json()["code"] == "acquisition_timeout"
