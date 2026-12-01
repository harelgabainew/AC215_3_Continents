"""Fetch only the two points or two calendar years needed by a claim."""

import logging
import os
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from time import monotonic, perf_counter
from zoneinfo import ZoneInfo

import httpx

from antagonist_contracts import ClaimSpec, Observation
from antagonist_ml.inference.check_periods import required_observations
from antagonist_ml.periods import observation_groups

from .catalog import CATALOG, valid_value
from .errors import DependencyUnavailable
from .logger import elapsed_ms
from .observation_transport import get as observation_get

LOGGER = logging.getLogger(__name__)
# FRED's "today" (St. Louis). A realtime date after it is rejected with HTTP 400,
# which a UTC date is every evening from 18:00/19:00 Central until midnight.
FRED_TIME_ZONE = ZoneInfo("America/Chicago")


def fred_vintage(at: datetime) -> str:
    """The current FRED vintage date at instant `at`: its calendar date in FRED's time zone."""
    return at.astimezone(FRED_TIME_ZONE).date().isoformat()


def _vintage_unavailable(response: httpx.Response) -> bool:
    """Only the explicit FRED/ALFRED capability error permits an unpinned retry."""
    if response.status_code != 400:
        return False
    try:
        error = response.json()
    except ValueError:
        return False
    return (
        isinstance(error, dict)
        and error.get("error_code") == 400
        and isinstance(error.get("error_message"), str)
        and "The series does not exist in ALFRED but may exist in FRED."
        in error["error_message"]
    )


class ObservationClient:
    def __init__(
        self,
        api_key: str | None = None,
        *,
        vintage=None,
        deadline=None,
        max_requests=256,
        cancel_event=None,
        before_request=None,
    ):
        self.vintage, self.deadline, self.max_requests = vintage, deadline, max_requests
        self.cancel_event = cancel_event
        self.before_request = before_request
        self.request_count = 0
        self.api_key = api_key if api_key is not None else os.getenv("FRED_API_KEY", "")

    def _request(self, params):
        # Every HTTP attempt, including the narrow ALFRED fallback, consumes the
        # same analysis budget. Never start another request after cancellation.
        if self.cancel_event is not None and self.cancel_event.is_set():
            raise DependencyUnavailable("Observation acquisition was cancelled.")
        remaining = self.deadline - monotonic() if self.deadline is not None else 30
        if remaining <= 0 or self.request_count >= self.max_requests:
            raise DependencyUnavailable(
                "The observation acquisition budget was exceeded."
            )
        self.request_count += 1
        if self.before_request is not None:
            self.before_request()
        # Accounting can itself take time; recompute before opening the socket.
        remaining = self.deadline - monotonic() if self.deadline is not None else 30
        if remaining <= 0:
            raise DependencyUnavailable("The observation acquisition budget was exceeded.")
        return observation_get(
            "https://api.stlouisfed.org/fred/series/observations",
            params=params,
            timeout=min(30, remaining),
            cancel_event=self.cancel_event,
        )

    def observations(self, claim: ClaimSpec) -> list[Observation]:
        if not self.api_key:
            LOGGER.error("fred_key_missing")
            raise DependencyUnavailable(
                "FRED_API_KEY is missing from the server environment."
            )
        requests = (
            [
                (sid, [day])
                for sid, day in required_observations(
                    claim.verification_check, CATALOG["series"]
                )
            ]
            if claim.verification_check
            else [(claim.series_id, group) for group in observation_groups(claim)]
        )
        if claim.verification_check and claim.verification_check.kind in {"range_high", "range_low"}:
            # Fetch contiguous monthly/quarterly runs in one request. Keep a
            # separate run across a YoY gap, so unrequested dates stay rejected.
            grouped = []
            for sid, days in requests:
                day = days[0]
                step = 1 if CATALOG["series"][sid]["frequency_short"] == "M" else 3
                previous = grouped[-1][1][-1] if grouped and grouped[-1][0] == sid else None
                distance = ((int(day[:4]) - int(previous[:4])) * 12 + int(day[5:7]) - int(previous[5:7])) if previous else None
                if distance == step:
                    grouped[-1][1].append(day)
                else:
                    grouped.append((sid, [day]))
            requests = grouped
        acquired = datetime.now(UTC)
        realtime = (
            {"realtime_start": self.vintage, "realtime_end": self.vintage}
            if self.vintage
            else {}
        )
        result = []
        series_id = None
        try:
            for series_id, periods in requests:
                meta = CATALOG["series"][series_id]
                started = perf_counter()
                params = {
                    "api_key": self.api_key,
                    "series_id": series_id,
                    "file_type": "json",
                    "observation_start": periods[0],
                    "observation_end": periods[-1],
                    **realtime,
                    "units": "lin",
                    "sort_order": "asc",
                }
                response = self._request(params)
                if realtime and _vintage_unavailable(response):
                    # Some current-only series (e.g. SP500) reject ALFRED pins.
                    # Retry once, but keep the original interval as the required
                    # provenance below; a newer/different vintage still fails.
                    LOGGER.info(
                        "fred_vintage_pin_unavailable", extra={"series_id": series_id}
                    )
                    response = self._request(
                        {k: v for k, v in params.items() if k not in realtime}
                    )
                LOGGER.debug(
                    "fred_request_completed",
                    extra={
                        "series_id": series_id,
                        "status_code": response.status_code,
                        "duration_ms": elapsed_ms(started),
                    },
                )
                response.raise_for_status()
                payload = response.json()
                interval = {
                    key: payload[key] for key in ("realtime_start", "realtime_end")
                }
                if date.fromisoformat(interval["realtime_start"]) > date.fromisoformat(
                    interval["realtime_end"]
                ) or (realtime and interval != realtime):
                    raise ValueError("Unexpected realtime interval")
                # Require the first response's interval, including across midnight
                # and when a current-only series rejects explicit pin parameters.
                realtime = interval
                rows = payload["observations"]
                if (
                    not isinstance(rows, list)
                    or payload.get("units") != "lin"
                    or int(payload["count"]) != len(rows)
                    or len(rows) > len(periods)
                    or len({row["date"] for row in rows}) != len(rows)
                ):
                    raise ValueError("Unexpected observation response")
                for row in rows:
                    period = row["date"]
                    if period not in periods:
                        raise ValueError("Unexpected observation date")
                    value = row["value"]
                    if value == ".":
                        value = None
                    elif not isinstance(value, str) or not valid_value(
                        Decimal(value), meta
                    ):
                        raise ValueError("Invalid observation value")
                    start, end = row["realtime_start"], row["realtime_end"]
                    if (start, end) != (
                        realtime["realtime_start"],
                        realtime["realtime_end"],
                    ):
                        raise ValueError("Unexpected realtime interval")
                    result.append(
                        Observation(
                            observation_id=f"{series_id}:{period}",
                            series_id=series_id,
                            date=period,
                            value=value,
                            units=meta["units"],
                            source="FRED series/observations API",
                            provider=meta["provider"],
                            acquired_at=acquired,
                            realtime_start=start,
                            realtime_end=end,
                            frequency=meta["frequency"],
                            seasonal_adjustment=meta["seasonal_adjustment"],
                            geography=meta["geography"],
                            source_url=meta["source_url"],
                        )
                    )
            return result
        except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError,
            InvalidOperation,
        ) as error:
            # Never log str(error) for httpx: the request URL carries the API key.
            LOGGER.error(
                "fred_request_failed",
                extra={
                    "series_id": series_id,
                    "error_type": type(error).__name__,
                    "status_code": error.response.status_code
                    if isinstance(error, httpx.HTTPStatusError)
                    else None,
                    "reason": str(error) if type(error) is ValueError else None,
                },
            )
            raise DependencyUnavailable(
                "FRED could not return valid observations. Check the server key, network connection and provider availability."
            ) from None
