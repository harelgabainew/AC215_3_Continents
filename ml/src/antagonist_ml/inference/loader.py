"""Validate a plain JSON model bundle; no pickle execution or training at startup."""

import json
import math
from pathlib import Path
from antagonist_ml.catalog import CATALOG
from antagonist_ml.features import DIMENSION, FEATURE_VERSION, EmbeddingClient
from antagonist_ml.data.dataset import content_hash, REJECT
from antagonist_ml.baseline.classifier_baseline import SeriesSelector


def load_selector(path, encoder=None):
    try:
        artifact = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(artifact, dict):
            raise ValueError("Expected a model object")
        version = artifact.pop("model_version")
        if version != "linear-series-" + content_hash(artifact)[:16]:
            raise ValueError("Model checksum mismatch")
        if (
            artifact["format_version"] != 1
            or artifact["catalog_fingerprint"] != CATALOG["fingerprint"]
            or artifact["catalog_policy_version"] != CATALOG["version"]
            or artifact["embedding_revision"] != CATALOG["embedding_revision"]
            or artifact["feature_version"] != FEATURE_VERSION
            or artifact["dimension"] != DIMENSION
            or set(artifact["labels"]) != {"UNRATE", "PAYEMS", "CPIAUCSL", REJECT}
            or len(artifact["labels"]) != 4
        ):
            raise ValueError("Incompatible artifact")
        weights, intercept = artifact["weights"], artifact["intercept"]
        if (
            len(weights) != 4
            or len(intercept) != 4
            or any(len(row) != DIMENSION for row in weights)
        ):
            raise ValueError("Invalid dimensions")
        if any(
            not isinstance(x, (int, float)) or not math.isfinite(x)
            for row in [*weights, intercept]
            for x in row
        ):
            raise ValueError("Invalid coefficients")
        if not 0 <= artifact["threshold"] <= 1 or not 0 <= artifact["margin"] <= 1:
            raise ValueError("Invalid abstention thresholds")
        artifact["model_version"] = version
        return SeriesSelector(artifact, encoder or EmbeddingClient())
    except (OSError, ValueError, KeyError, TypeError):
        raise ValueError(
            "The series-selector artifact is missing, corrupt or incompatible. Run the training job for this catalog."
        ) from None
