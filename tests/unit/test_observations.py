# Fetches only the needed FRED points; missing is not zero.
from datetime import UTC, datetime

import httpx
import pytest

import antagonist_api.observations as observations
from antagonist_api.catalog import CATALOG
from antagonist_api.errors import DependencyUnavailable
from antagonist_api.observations import ObservationClient


def payload(period, value="3.9"):
    today = datetime.now(UTC).date().isoformat()
    return {
        "units": "lin",
        "count": 1,
        "realtime_start": today,
        "realtime_end": today,
        "observations": [
            {
                "date": period,
                "value": value,
                "realtime_start": today,
                "realtime_end": today,
            }
        ],
    }


def response(body):
    return httpx.Response(
        200,
        json=body,
        request=httpx.Request(
            "GET", "https://api.stlouisfed.org/fred/series/observations"
        ),
    )


def test_fetches_only_two_points_and_preserves_provenance(monkeypatch, claim):
    calls = []

    def get(url, **kwargs):
        calls.append(kwargs["params"])
        period = kwargs["params"]["observation_start"]
        return response(payload(period, "3.9" if period == claim.period_a else "4.1"))

    monkeypatch.setattr(observations, "observation_get", get)
    rows = ObservationClient("test-secret").observations(claim)
    assert [row.value for row in rows] == ["3.9", "4.1"]
    assert rows[0].acquired_at == rows[1].acquired_at
    assert rows[0].acquired_at.tzinfo
    assert len(calls) == 2
    assert {item["observation_start"] for item in calls} == {
        claim.period_a,
        claim.period_b,
    }
    for params in calls:
        assert params["observation_start"] == params["observation_end"]
        assert params["series_id"] == "UNRATE" and params["units"] == "lin"
        assert "frequency" not in params
    assert "realtime_start" not in calls[0]
    assert (
        calls[1]["realtime_start"] == calls[1]["realtime_end"] == rows[0].realtime_start
    )


def test_missing_is_not_zero(monkeypatch, claim):
    monkeypatch.setattr(
        observations,
        "observation_get",
        lambda *a, **k: response(payload(k["params"]["observation_start"], ".")),
    )
    assert all(
        row.value is None for row in ObservationClient("key").observations(claim)
    )


def test_no_observation_is_not_an_outage(monkeypatch, claim):
    monkeypatch.setattr(
        observations,
        "observation_get",
        lambda *a, **k: response(
            {**payload(claim.period_a), "count": 0, "observations": []}
        ),
    )
    assert ObservationClient("key").observations(claim) == []


@pytest.mark.parametrize("value", ["NaN", "Infinity", "oops", "-1", "101", 3.9])
def test_corrupt_unrate_values_are_operational_errors(monkeypatch, claim, value):
    monkeypatch.setattr(
        observations,
        "observation_get",
        lambda *a, **k: response(payload(k["params"]["observation_start"], value)),
    )
    with pytest.raises(DependencyUnavailable):
        ObservationClient("key").observations(claim)


@pytest.mark.parametrize(
    "series_id,value", [("PAYEMS", "159000"), ("CPIAUCSL", "313.5"), ("T10Y2Y", "-0.4")]
)
def test_other_units_and_negative_spreads_are_preserved(
    monkeypatch, claim, series_id, value
):
    claim.series_id = series_id
    monkeypatch.setattr(
        observations,
        "observation_get",
        lambda *a, **k: response(payload(k["params"]["observation_start"], value)),
    )
    rows = ObservationClient("key").observations(claim)
    assert (
        rows[0].value == value
        and rows[0].units == CATALOG["series"][series_id]["units"]
    )


def test_provider_failure_redacts_key(monkeypatch, claim):
    def fail(*a, **k):
        raise httpx.ConnectError("https://fred.example/?api_key=VERY_SECRET")

    monkeypatch.setattr(observations, "observation_get", fail)
    with pytest.raises(DependencyUnavailable) as error:
        ObservationClient("VERY_SECRET").observations(claim)
    assert "VERY_SECRET" not in str(error.value) and error.value.__suppress_context__


def test_missing_key_does_not_request(monkeypatch, claim):
    monkeypatch.setattr(
        observations, "observation_get", lambda *a, **k: pytest.fail("Network must not run")
    )
    with pytest.raises(DependencyUnavailable):
        ObservationClient("").observations(claim)


@pytest.mark.parametrize(
    "kind",
    [
        "duplicate",
        "truncated",
        "transformed",
        "bad_realtime",
        "wrong_date",
        "wrong_vintage",
    ],
)
def test_incomplete_or_inconsistent_payload(monkeypatch, claim, kind):
    body = payload(claim.period_a)
    if kind == "duplicate":
        body["observations"] *= 2
        body["count"] = 2
    if kind == "truncated":
        body["count"] = 3
    if kind == "transformed":
        body["units"] = "pch"
    if kind == "bad_realtime":
        body["observations"][0]["realtime_start"] = "not-a-date"
    if kind == "wrong_date":
        body["observations"][0]["date"] = "1900-01-01"
    if kind == "wrong_vintage":
        body["observations"][0]["realtime_start"] = "2020-01-01"
    monkeypatch.setattr(observations, "observation_get", lambda *a, **k: response(body))
    with pytest.raises(DependencyUnavailable):
        ObservationClient("key").observations(claim)


def test_second_request_uses_provider_date_not_the_machine_date(monkeypatch, claim):
    calls = []

    def get(url, **kwargs):
        calls.append(kwargs["params"])
        body = payload(kwargs["params"]["observation_start"])
        body["realtime_start"] = body["realtime_end"] = "2024-12-31"
        body["observations"][0]["realtime_start"] = body["observations"][0][
            "realtime_end"
        ] = "2024-12-31"
        return response(body)

    monkeypatch.setattr(observations, "observation_get", get)
    rows = ObservationClient("key").observations(claim)
    assert calls[1]["realtime_start"] == "2024-12-31"
    assert all(row.realtime_start == "2024-12-31" for row in rows)


# Recorded FRED rejection for SP500/DJIA historical realtime parameters.
NO_ALFRED = {
    "error_code": 400,
    "error_message": (
        "Bad Request.  The series does not exist in ALFRED but may exist in FRED.  "
        "Try setting realtime_start and realtime_end to today's date or removing "
        "the realtime_start and realtime_end variables."
    ),
}


@pytest.mark.parametrize("series_id", ["SP500", "DJIA"])
def test_non_archived_series_retry_preserves_the_original_realtime_interval(
    monkeypatch, claim, series_id
):
    claim.series_id = series_id
    calls = []

    def get(url, **kwargs):
        params = kwargs["params"]
        calls.append(params.copy())
        if "realtime_start" in params:
            return httpx.Response(
                400, json=NO_ALFRED, request=httpx.Request("GET", url)
            )
        return response(payload(params["observation_start"]))

    monkeypatch.setattr(observations, "observation_get", get)
    rows = ObservationClient("key").observations(claim)
    assert len(calls) == 3
    assert len(rows) == 2
    assert rows[0].realtime_start == rows[1].realtime_start
    assert rows[0].realtime_end == rows[1].realtime_end
    assert (
        calls[1]["observation_start"] == calls[2]["observation_start"] == claim.period_b
    )
    assert "realtime_start" in calls[1]
    assert "realtime_start" not in calls[2] and "realtime_end" not in calls[2]
    assert (
        calls[0]["observation_start"] == calls[0]["observation_end"] == claim.period_a
    )
    assert calls[2]["observation_start"] == calls[2]["observation_end"]


def test_non_archived_retry_must_not_mix_realtime_intervals(monkeypatch, claim):
    calls = []

    def get(url, **kwargs):
        calls.append(kwargs["params"].copy())
        if len(calls) == 2:
            return httpx.Response(
                400, json=NO_ALFRED, request=httpx.Request("GET", url)
            )
        body = payload(kwargs["params"]["observation_start"])
        if len(calls) == 1:
            body["realtime_start"] = body["realtime_end"] = "2024-12-31"
            body["observations"][0]["realtime_start"] = "2024-12-31"
            body["observations"][0]["realtime_end"] = "2024-12-31"
        return response(body)

    monkeypatch.setattr(observations, "observation_get", get)
    with pytest.raises(DependencyUnavailable):
        ObservationClient("key").observations(claim)
    assert len(calls) == 3


@pytest.mark.parametrize(
    "status,body",
    [
        (
            400,
            {
                "error_code": 400,
                "error_message": "Bad Request. The api_key is invalid.",
            },
        ),
        (500, NO_ALFRED),
        (400, [NO_ALFRED]),
    ],
)
def test_unrelated_provider_failure_is_not_retried_without_a_pin(
    monkeypatch, claim, status, body
):
    calls = []

    def get(url, **kwargs):
        calls.append(kwargs["params"].copy())
        if len(calls) == 1:
            return response(payload(claim.period_a))
        return httpx.Response(status, json=body, request=httpx.Request("GET", url))

    monkeypatch.setattr(observations, "observation_get", get)
    with pytest.raises(DependencyUnavailable):
        ObservationClient("key").observations(claim)
    assert len(calls) == 2


def test_argument_acquisition_budget_prevents_network(claim, monkeypatch):
    from time import monotonic

    from antagonist_api.errors import DependencyUnavailable
    from antagonist_api.observations import ObservationClient

    def unexpected(*args, **kwargs):
        pytest.fail("budget exceeded request must not reach FRED")

    monkeypatch.setattr("antagonist_api.observations.observation_get", unexpected)
    for client in (
        ObservationClient("test", deadline=monotonic() - 1),
        ObservationClient("test", max_requests=0),
    ):
        with pytest.raises(DependencyUnavailable, match="budget"):
            client.observations(claim)


def test_current_only_retry_consumes_budget(monkeypatch, claim):
    calls = []

    def get(url, **kwargs):
        calls.append(kwargs)
        return httpx.Response(400, json=NO_ALFRED, request=httpx.Request("GET", url))

    monkeypatch.setattr(observations, "observation_get", get)
    client = ObservationClient("test", vintage="2026-11-04", max_requests=1)
    with pytest.raises(DependencyUnavailable, match="budget"):
        client.observations(claim)
    assert len(calls) == client.request_count == 1


@pytest.mark.parametrize("current_only", [False, True])
def test_cancelled_fetch_does_not_start_next_http_request(
    monkeypatch, claim, current_only
):
    from threading import Event

    cancelled = Event()
    calls = []

    def get(url, **kwargs):
        calls.append(kwargs)
        cancelled.set()
        if current_only:
            return httpx.Response(
                400, json=NO_ALFRED, request=httpx.Request("GET", url)
            )
        return response(payload(kwargs["params"]["observation_start"]))

    monkeypatch.setattr(observations, "observation_get", get)
    client = ObservationClient(
        "test",
        vintage=datetime.now(UTC).date().isoformat(),
        cancel_event=cancelled,
    )
    with pytest.raises(DependencyUnavailable, match="cancelled"):
        client.observations(claim)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "instant, expected",
    [
        # 18:05 CST on Nov 10: the UTC date (Nov 11) is ahead of FRED's today.
        ("2026-11-11T00:05:00+00:00", "2026-11-10"),
        ("2026-11-11T05:59:59+00:00", "2026-11-10"),
        ("2026-11-11T06:00:00+00:00", "2026-11-11"),
        ("2026-11-10T12:00:00+00:00", "2026-11-10"),
        # Daylight time (CDT, UTC-5) moves the boundary to 05:00 UTC.
        ("2026-07-01T04:59:59+00:00", "2026-06-30"),
        ("2026-07-01T05:00:00+00:00", "2026-07-01"),
        # Instants in other zones convert the same way.
        ("2026-11-11T09:30:00+09:00", "2026-11-10"),
    ],
)
def test_fred_vintage_uses_fred_calendar_date(instant, expected):
    from antagonist_api.observations import fred_vintage

    assert fred_vintage(datetime.fromisoformat(instant)) == expected


def test_pipeline_pins_fred_vintage_in_fred_time_zone(monkeypatch):
    from antagonist_api.orchestration import argument_pipeline

    captured = {}

    class Stop(Exception):
        pass

    def fake_client(**kwargs):
        captured.update(kwargs)
        raise Stop

    monkeypatch.setattr(argument_pipeline, "ObservationClient", fake_client)
    pipeline = argument_pipeline.ArgumentPipeline(provider=object(), retriever=object())
    with pytest.raises(Stop):
        pipeline.analyze(
            "The unemployment rate rose.",
            now=datetime(2026, 11, 11, 0, 5, tzinfo=UTC),
        )
    assert captured["vintage"] == "2026-11-10"
