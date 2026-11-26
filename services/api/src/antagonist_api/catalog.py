"""One catalog and numerical policy for all consumers."""

import yaml

from antagonist_ml.catalog import CATALOG, ROOT, valid_value

__all__ = ["CATALOG", "POLICY", "ROOT", "valid_value"]

POLICY = yaml.safe_load(
    (ROOT / "configs/verifier_policy.yaml").read_text(encoding="utf-8")
)
