# Catalog refresh script needs labels for new series.
import pytest

from scripts.refresh_fred_catalog import carry_stock_flow


def test_refresh_carries_labels_for_unchanged_definitions_and_accepts_new_labels():
    previous = [
        {"id": "GDP", "title": "Output", "stock_flow": "flow"},
        {"id": "OLD", "title": "Dropped", "stock_flow": "stock"},
    ]
    records = [
        {"id": "GDP", "title": "Output", "observation_end": "2026-07-01"},
        {"id": "BAL", "title": "Outstanding balance"},
    ]
    assert carry_stock_flow(records, previous, {"BAL": "stock"}) == [
        {**records[0], "stock_flow": "flow"},
        {**records[1], "stock_flow": "stock"},
    ]


def test_refresh_requires_explicit_labels_for_new_and_redefined_series():
    previous = [{"id": "A", "units": "Dollars", "stock_flow": "flow"}]
    records = [{"id": "A", "units": "Percent"}, {"id": "B"}]
    with pytest.raises(ValueError, match="stock_flow for: A, B"):
        carry_stock_flow(records, previous, {})
    with pytest.raises(ValueError, match="not in the refreshed catalog: TYPO"):
        carry_stock_flow(records, previous, {"TYPO": "stock"})
