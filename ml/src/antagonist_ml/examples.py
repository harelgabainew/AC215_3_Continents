"""Metadata-derived claim templates; no observations or truth labels are generated."""

from antagonist_ml.catalog import CATALOG

WORDS = {"higher": "increased", "lower": "decreased", "unchanged": "was unchanged"}


def series_examples():
    result = []
    for series_id, meta in CATALOG["series"].items():
        a, b = meta["observation_start"], meta["observation_end"]
        result.append(
            {
                "series_id": series_id,
                "title": meta["title"],
                "units": meta["units"],
                "frequency": meta["frequency"],
                "seasonal_adjustment": meta["seasonal_adjustment"],
                "period_a": a,
                "period_b": b,
                "source_url": meta["source_url"],
                "examples": {
                    op: f"{series_id} {word} from {a} to {b}."
                    for op, word in WORDS.items()
                },
            }
        )
    return result


def labeled_examples():
    for row in series_examples():
        for operator, text in row["examples"].items():
            yield {
                "example_id": f"{row['series_id']}:{operator}",
                "origin": "synthetic_template",
                "family_id": row["series_id"],
                "text": text,
                "expected": {
                    "series_id": row["series_id"],
                    "period_a": row["period_a"],
                    "period_b": row["period_b"],
                    "operator": operator,
                },
                "verdict": None,
                "observations_fetched": False,
                "catalog_version": CATALOG["metadata_version"],
            }
