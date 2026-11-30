"""Author controlled contract fixtures. No provider calls or factual evidence.

The unit-test builders explicitly supply source interpretations and Jev choices.
This script is not an application dependency or evaluation runner.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "services/api/src"), str(ROOT / "ml/src")]
from antagonist_contracts.preparation import PreparationResult  # noqa: E402
from tests.unit.test_preparation import prepare, proposal  # noqa: E402


def main():
    values = {"ready": prepare()}
    raw = proposal()
    raw["predicates"][0]["interpretation"].update(periods=[], missing=["periods"])
    values["partial_ready"] = prepare(raw)
    raw["predicates"] = raw["predicates"][:1]
    values["needs_input"] = prepare(raw)
    for status in ("failed", "cancelled", "expired"):
        values[status] = PreparationResult.model_validate(
            {**values["ready"].model_dump(), "status": status}
        )
    values["not_verifiable"] = prepare({"predicates": []})
    for name, value in values.items():
        target = ROOT / f"packages/contracts/examples/preparation_result.{name}.json"
        target.write_text(
            json.dumps(value.model_dump(mode="json"), indent=2) + "\n", encoding="utf-8"
        )
    print("Wrote seven controlled preparation fixtures; no real providers called.")


if __name__ == "__main__":
    main()
