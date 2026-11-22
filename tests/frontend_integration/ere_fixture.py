"""Test-only frozen artifact and generated observations for both HTTP versions.

The tests image contains this module; runtime images cannot import it.
"""

from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import numpy as np

from antagonist_ere.main import create_app
from tests.ml.test_ere_artifacts import synthetic_bundle


_temporary = TemporaryDirectory(prefix="antagonist-browser-ere-")
_directory, *_ = synthetic_bundle.__wrapped__(Path(_temporary.name))
_vintage = "2010-01-02"
_series = ("UNRATE", "RSAFS", "INDPRO", "FEDFUNDS", "BUSLOANS", "MCOILWTICO")
_rng = np.random.default_rng(815)
_values = {sid: 50 + _rng.normal(size=120) for sid in _series}
_values["UNRATE"][1:] = 50 + 0.8 * (_values["RSAFS"][:-1] - 50) + _rng.normal(scale=0.25, size=119)


def fred(request):
    params = request.url.params
    if params["series_id"] == "PCE":
        return httpx.Response(502)
    assert params["observation_start"] == "2000-01-01"
    assert params["observation_end"] == "2009-12-31"
    observations = [
        {"date": f"{2000 + i // 12:04d}-{i % 12 + 1:02d}-01", "value": str(value),
         "realtime_start": _vintage, "realtime_end": _vintage}
        for i, value in enumerate(_values[params["series_id"]])
    ]
    return httpx.Response(200, json={
        "realtime_start": _vintage, "realtime_end": _vintage,
        "offset": 0, "count": len(observations), "observations": observations,
    })


app = create_app(
    artifact_dir=_directory, fred_api_key="fixture-key",
    fred_transport=httpx.MockTransport(fred), today=lambda: date.fromisoformat(_vintage),
)
