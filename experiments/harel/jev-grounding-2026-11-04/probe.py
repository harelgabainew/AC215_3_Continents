"""Small authenticated capability probe. Never print or serialize credentials."""

import json
import logging
from pathlib import Path
from time import perf_counter

from dotenv import dotenv_values
from typesafe_sdk import Choice, Noul, RetryPolicy, TypeSafeClient

ROOT = Path(__file__).resolve().parents[3]
MODEL = "jev-1.14.0"


def load_key() -> str:
    key = dotenv_values(ROOT / ".env").get("JEV_API_KEY")
    if not key or not key.strip():
        raise RuntimeError("JEV_API_KEY is absent or empty in the repository .env")
    return key.strip()


def client() -> TypeSafeClient:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    return TypeSafeClient(
        api_key=load_key(), base_url="https://api.typesafe.ai", model=MODEL,
        timeout=30.0, retry=RetryPolicy(max_retries=0),
    )


if __name__ == "__main__":
    output = {"requested_model": MODEL, "retries": 0}
    try:
        with client() as api:
            models = api.models.list()
            output["available_models"] = models.model_dump(mode="json")
            started = perf_counter()
            answer = api.system_one(
                state={"claim": "US unemployment fell between January and February 2024."},
                questions={
                    "direction": Choice(
                        instructions="Which direction of change does `claim` assert? Interpret wording, not factual truth.",
                        criteria={"higher": "An increase", "lower": "A decrease", "unchanged": "No change"},
                    ),
                    "has_direction": Noul(instructions="Does `claim` explicitly assert a direction of change?"),
                },
            )
            output.update(response=answer.model_dump(mode="json"), elapsed_ms=(perf_counter() - started) * 1000)
    except Exception as exc:
        output.update(error_type=type(exc).__name__, status_code=getattr(exc, "status", getattr(exc, "status_code", None)))
    encoded = json.dumps(output, indent=2)
    assert load_key() not in encoded, "Credential unexpectedly present in output; refusing to write"
    directory = Path(__file__).parent / "runs"
    directory.mkdir(exist_ok=True)
    (directory / "connectivity-probe.json").write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    if "error_type" in output:
        raise SystemExit(1)
