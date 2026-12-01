import gc
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for path in (
    ROOT,
    ROOT / "services/api/src",
    ROOT / "packages/contracts/src",
    ROOT / "ml/src",
):
    sys.path.insert(0, str(path))


@pytest.fixture(autouse=True)
def release_completed_test_cycles():
    """Release test apps retained by the locked FastAPI callable caches.

    These caches hold route closures, and hence entire apps/schema validators.
    Hundreds of independently constructed test apps otherwise exhaust memory.
    Production has one app; its caching and collection policy are unchanged.
    """
    yield
    models = sys.modules.get("fastapi.dependencies.models")
    populated = False
    for name in ("_is_gen_callable_cached", "_is_async_gen_callable_cached", "_is_coroutine_callable_cached"):
        cache = getattr(models, name, None)
        if cache is not None:
            populated = populated or bool(cache.cache_info().currsize)
            cache.cache_clear()
    if populated:
        gc.collect()


@pytest.fixture
def candidate():
    from antagonist_contracts import SeriesCandidate

    return SeriesCandidate(
        series_id="UNRATE",
        title="Unemployment Rate",
        units="Percent",
        frequency="Monthly",
        seasonal_adjustment="Seasonally Adjusted",
        provider="FRED / U.S. Bureau of Labor Statistics",
        chunk_id="UNRATE",
        score=0.2,
        score_type="cosine distance (synthetic test score)",
        embedding_revision="914f7f89142e33e77833254d9c9b90c3cef7303b",
        source_url="https://fred.stlouisfed.org/series/UNRATE",
    )


@pytest.fixture
def claim(candidate):
    from tests.reference.grounding import EXAMPLE, ClaimGrounder

    return ClaimGrounder().ground(EXAMPLE, [candidate])


@pytest.fixture
def observations():
    # Synthetic values for offline tests; never used by the running application.
    from antagonist_contracts import Observation

    return [
        Observation(
            observation_id=f"test-{period}",
            series_id="UNRATE",
            date=period,
            value=value,
            units="Percent",
            source="Synthetic test fixture",
            provider="Test fixture",
            acquired_at="2026-10-15T10:00:00Z",
            realtime_start="2026-10-15",
            realtime_end="2026-10-15",
            frequency="Monthly",
            seasonal_adjustment="Seasonally Adjusted",
            geography="United States",
        )
        for period, value in [("2024-05-01", "3.9"), ("2024-06-01", "4.1")]
    ]
