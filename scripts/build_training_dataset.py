"""Fetch the pilot's exact FRED points and save reproducible labeled cases."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services/api/src"))
from antagonist_api.observations import ObservationClient
from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier
from antagonist_ml.catalog import CATALOG
from antagonist_ml.data.dataset import write_dataset, content_hash, DATASET_VERSION
from antagonist_ml.data.build_splits import audit_splits
from antagonist_ml.data.generate_synthetic_claims import generate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "ml/data/training/series_selector_v1.jsonl",
    )
    args = parser.parse_args()
    rows = generate(ObservationClient().observations, QuantitativeVerifier().verify)
    write_dataset(args.output, rows)
    manifest = {
        "version": DATASET_VERSION,
        "origin": "synthetic",
        "human_reviewed": False,
        "catalog_fingerprint": CATALOG["fingerprint"],
        "count": len(rows),
        "dataset_sha256": content_hash([r.model_dump(mode="json") for r in rows]),
        "splits": audit_splits(rows),
        "limitations": "Controlled authored templates with real FRED evidence; not natural claims or a human-reviewed golden test. Latest revised values at recorded retrieval time.",
    }
    args.output.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
