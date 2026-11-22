"""Stock/flow validation and stable provider-only identity for reranking."""

import hashlib
import json


STOCK_FLOW_FIELD = "stock_flow"
STOCK_FLOW_VALUES = ("stock", "flow")


def catalog_bytes(snapshot: dict) -> bytes:
    # The pinned provider snapshot and v1 reranker use exact CRLF bytes.
    return (json.dumps(snapshot, indent=2) + "\n").replace("\n", "\r\n").encode("utf-8")


def reranker_catalog_fingerprint(snapshot: dict) -> str:
    provider_snapshot = {
        **snapshot,
        "series": [
            {key: value for key, value in row.items() if key != STOCK_FLOW_FIELD}
            for row in snapshot["series"]
        ],
    }
    return hashlib.sha256(catalog_bytes(provider_snapshot)).hexdigest()


def validate_stock_flow(records: list[dict]) -> None:
    invalid = sorted(
        row["id"] for row in records if row.get(STOCK_FLOW_FIELD) not in STOCK_FLOW_VALUES
    )
    if invalid:
        raise ValueError(f"Missing or invalid stock_flow for: {', '.join(invalid)}")
