"""Fetch only the two points or two calendar years needed by a claim."""

import logging
import os
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from time import perf_counter
import httpx
from antagonist_contracts import ClaimSpec, Observation
from antagonist_ml.periods import observation_groups
from antagonist_ml.inference.check_periods import required_observations
from .catalog import CATALOG, valid_value
from .errors import DependencyUnavailable
from .logger import elapsed_ms

LOGGER = logging.getLogger(__name__)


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
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key if api_key is not None else os.getenv("FRED_API_KEY", "")

    def observations(self, claim: ClaimSpec) -> list[Observation]:
        if not self.api_key:
            LOGGER.error("fred_key_missing")
            raise DependencyUnavailable(
                "FRED_API_KEY is missing from the server environment."
            )
        requests = (
            [(sid, [day]) for sid, day in required_observations(claim.verification_check, CATALOG["series"])]
            if claim.verification_check else [(claim.series_id, group) for group in observation_groups(claim)]
        )
        acquired = datetime.now(timezone.utc)
        realtime = {}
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
                response = httpx.get(
                    "https://api.stlouisfed.org/fred/series/observations",
                    params=params,
                    timeout=30,
                )
                if realtime and _vintage_unavailable(response):
                    # Some current-only series (e.g. SP500) reject ALFRED pins.
                    # Retry once, but keep the original interval as the required
                    # provenance below; a newer/different vintage still fails.
                    LOGGER.info("fred_vintage_pin_unavailable", extra={"series_id": series_id})
                    response = httpx.get(
                        "https://api.stlouisfed.org/fred/series/observations",
                        params={k: v for k, v in params.items() if k not in realtime},
                        timeout=30,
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
        except (httpx.HTTPError, ValueError, KeyError, TypeError, InvalidOperation) as error:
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
