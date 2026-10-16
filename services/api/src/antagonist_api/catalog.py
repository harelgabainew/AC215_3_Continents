"""One catalog and numerical policy for all consumers."""

from antagonist_ml.catalog import CATALOG, ROOT, valid_value
import yaml

POLICY = yaml.safe_load(
    (ROOT / "configs/verifier_policy.yaml").read_text(encoding="utf-8")
)
