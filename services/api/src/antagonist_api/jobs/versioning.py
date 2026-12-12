"""Immutable in-flight implementation and public provider configuration identity."""
import hashlib
import json
import os
from pathlib import Path

import antagonist_contracts
import antagonist_ml

PUBLIC_CONFIG = {
    "JEV_MIN_PROBABILITY": "0.65",
    "PHASE5_REPORTS_ENABLED": "false",
    "DISCUSSION_GENERATION_PROVIDER": "disabled", "DISCUSSION_GENERATION_MODEL": "",
    "DISCUSSION_GENERATION_BASE_URL": "", "DISCUSSION_VERTEX_PROJECT": "",
    "DISCUSSION_VERTEX_LOCATION": "global", "DISCUSSION_GENERATION_TIMEOUT": "240",
    "DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS": "4096", "DISCUSSION_GENERATION_CONTEXT_TOKENS": "131072",
    "RAG_API_URL": "http://rag_api:8001", "RAG_AUTH": "", "ERE_API_URL": "", "ERE_AUTH": "",
    "ERE_ON_DEMAND": "false", "ERE_MODEL_CONTEXT": "false",
    "DISCUSSION_RELEASE_ID": "",
}


def runtime_manifest(settings, env=None):
    env = os.environ if env is None else env
    roots = {
        "api": Path(__file__).resolve().parents[1],
        "ml": Path(antagonist_ml.__file__).resolve().parent,
        "contracts": Path(antagonist_contracts.__file__).resolve().parent,
    }
    sources = {}
    for label, root in roots.items():
        for path in sorted(root.rglob("*.py")):
            text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
            sources[f"{label}/{path.relative_to(root).as_posix()}"] = hashlib.sha256(text.encode()).hexdigest()
    config = {key: env.get(key, default) for key, default in PUBLIC_CONFIG.items()}
    config["DISCUSSION_VERTEX_PROJECT"] = env.get("DISCUSSION_VERTEX_PROJECT", env.get("DISCUSSION_PROJECT_ID", ""))
    config["synthesis_enabled"] = settings.synthesis_enabled
    config["preparation_enabled"] = settings.preparation_enabled
    config["preparation_generation_calls"] = settings.preparation_generation_calls
    config["max_daily_jobs"] = settings.max_daily_jobs
    config["daily_budget_multiplier"] = settings.daily_budget_multiplier
    config["unlimited_local_daily_usage"] = settings.unlimited_local_daily_usage
    from ..catalog import CATALOG, POLICY
    manifest = {"source_sha256": sources, "configuration": config,
                "catalog_fingerprint": CATALOG["fingerprint"], "verifier_policy": POLICY}
    revision = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return revision, manifest
