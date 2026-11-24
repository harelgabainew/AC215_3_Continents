"""Generate 3,000 executable examples from catalog metadata without numerical labels."""

import json
from pathlib import Path

from antagonist_ml.examples import labeled_examples

if __name__ == "__main__":
    path = (
        Path(__file__).resolve().parents[1] / "ml/data/examples/fred_popular_1000.jsonl"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = list(labeled_examples())
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    print(
        f"Generated {len(rows)} templates across {len({row['family_id'] for row in rows})} series; verdicts unlabeled."
    )
