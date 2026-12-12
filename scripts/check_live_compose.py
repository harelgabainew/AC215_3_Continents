"""Validate the full local profile using Compose, without credentials or a daemon.

Run from any directory. The example env plus explicit placeholders avoids reading
the user's .env or printing a rendered configuration containing credentials.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "compose.yaml", "compose.discussion.yaml", "compose.vertex.yaml",
    "compose.preparation.yaml", "compose.preparation.vertex.yaml", "compose.live.yaml",
)
PROFILES = ("discussion", "preparation", "ere")


def main() -> None:
    # Do not inherit application credentials/config from the invoking shell.
    env = {k: v for k, v in os.environ.items() if not k.startswith((
        "DISCUSSION_", "CLAIM_", "ERE_", "RERANKER_", "FRED_", "JEV_", "COMPOSE_",
        "PHASE5_", "LOCAL_UNLIMITED_",
    ))}
    with tempfile.TemporaryDirectory(prefix="antagonist-live-config-") as tmp:
        adc = Path(tmp) / "placeholder-adc.json"
        adc.write_text("{}", encoding="utf-8")
        env.update(FRED_API_KEY="config-only", JEV_API_KEY="config-only",
                   DISCUSSION_ADC_PATH=adc.as_posix(),
                   DISCUSSION_VERTEX_PROJECT="config-only-project")
        cmd = ["docker", "compose", "--env-file", str(ROOT / ".env.example")]
        for filename in FILES:
            cmd.extend(("-f", str(ROOT / filename)))
        for profile in PROFILES:
            cmd.extend(("--profile", profile))
        result = subprocess.run(cmd + ["config", "--format", "json"], cwd=ROOT,
                                env=env, text=True, capture_output=True, check=True)
        services = json.loads(result.stdout)["services"]
        expected = {"api", "web", "rag_api", "chroma", "ingest", "ere",
                    "discussion_worker", "claim_preparation_worker"}
        assert set(services) == expected, f"Unexpected selected services: {sorted(services)}"
        keys = ("CLAIM_PREPARATION_ENABLED", "DISCUSSION_PREPARATION_ENABLED",
                "DISCUSSION_SYNTHESIS_ENABLED", "PHASE5_REPORTS_ENABLED",
                "CLAIM_ASSESSMENT_ENABLED", "ERE_MODEL_CONTEXT", "ERE_ON_DEMAND")
        common = services["api"]["environment"]
        for name in ("api", "discussion_worker", "claim_preparation_worker"):
            values = services[name]["environment"]
            assert all(values[k] == "true" for k in keys), f"Disabled feature in {name}"
            for key in (*keys, "ERE_API_URL", "ERE_TIMEOUT_SECONDS",
                        "DISCUSSION_GENERATION_PROVIDER", "DISCUSSION_GENERATION_MODEL",
                        "DISCUSSION_GENERATION_CONTEXT_TOKENS",
                        "DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS", "DISCUSSION_VERTEX_PROJECT"):
                assert values[key] == common[key], f"Mismatched {key}: {name}"
            mounts = [m for m in services[name].get("volumes", [])
                      if m["target"] == "/run/credentials/google-adc.json"]
            assert len(mounts) == (0 if name == "api" else 1), f"Wrong ADC owner: {name}"
            assert all(m.get("read_only") for m in mounts), f"Writable ADC mount: {name}"
        assert services["rag_api"]["environment"]["RERANKER_MODE"] == "shadow"
        assert services["ere"]["environment"]["ERE_MODEL_CONTEXT"] == "true"
        ports = [(name, p) for name, service in services.items() for p in service.get("ports", [])]
        assert {name for name, _ in ports} == {"api", "web", "rag_api"}
        assert all(p["host_ip"] == "127.0.0.1" for _, p in ports)
        assert not services["api"]["environment"].get("AUTH_MODE")
        assert common["LOCAL_UNLIMITED_DAILY_USAGE"] == "false"
    print("Live Compose: 8 services, matching features, worker-only read-only ADC, shadow reranker, loopback ports; no provider calls.")


if __name__ == "__main__":
    main()
