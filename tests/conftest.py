from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
for path in (
    ROOT,
    ROOT / "services/api/src",
    ROOT / "packages/contracts/src",
    ROOT / "ml/src",
):
    sys.path.insert(0, str(path))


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
    from antagonist_ml.inference.grounding import ClaimGrounder, EXAMPLE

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
