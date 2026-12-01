"""Two approved original-image baselines; share integrated allowance without reset.

Run inside the preserved original API image, without the candidate PYTHONPATH.
No production imports this script. A started case cannot be replayed.
"""

import argparse
import json
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic
from uuid import uuid4

from antagonist_api.ere_client import EREClient
from antagonist_api.extraction.jev_client import JevClient
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_api.observations import ObservationClient
from antagonist_api.orchestration.argument_pipeline import ArgumentPipeline
from antagonist_api.retrieval import SeriesRetriever

KEY = "preparation_integrated_validation_ms4_20261130_b"
CASES = ("control-compound-level", "control-false-level")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--approved", action="store_true")
    args = parser.parse_args()
    if not args.approved:
        raise SystemExit("Explicit integrated batch approval required")
    store = SQLiteDocuments(DiscussionSettings.from_env().sqlite_path)
    inputs = {v["id"]: v for v in json.loads(args.fixtures.read_text())}

    def checked(ledger):
        now = datetime.now(UTC)
        batch = ledger[KEY]
        if (
            batch["approval"] != "Harel approved the bounded integrated batch"
            or now.isoformat() >= batch["expires_at"]
            or ledger["day"] != batch["day"]
            or ledger["day"] != now.date().isoformat()
        ):
            raise RuntimeError("Integrated allowance expired")
        return batch

    def save(path, value):
        path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")

    def run_case(name):
        folder = args.output / name
        folder.mkdir(parents=True, exist_ok=False)

        def start(values):
            ledger = values["admission"]
            batch = checked(ledger)
            runs = batch.setdefault("legacy_baselines", {})
            if name in runs:
                raise RuntimeError("Baseline already started; no implicit replay")
            runs[name] = {"started_at": datetime.now(UTC).isoformat(), "calls": {}}
            return {"admission": ledger}, None

        store.transact(["admission"], start)
        started = monotonic()
        deadline = started + 300

        def account(reservation, call_id=None):
            def update(values):
                ledger = values["admission"]
                batch = checked(ledger)
                calls = batch["legacy_baselines"][name]["calls"]
                previous = calls[call_id]["reservation"] if call_id else {}
                proposed = dict(ledger["usage"])
                for key, amount in reservation.items():
                    if type(amount) is not int or amount < 0:
                        raise ValueError("Invalid usage")
                    proposed[key] = proposed.get(key, 0) + amount - previous.get(key, 0)
                if any(proposed.get(k, 0) > n for k, n in batch["daily_limits"].items()):
                    raise RuntimeError("Integrated allowance exhausted")
                identity = call_id or str(uuid4())
                calls[identity] = dict(reservation=reservation, measured=bool(call_id))
                ledger["usage"] = proposed
                return {"admission": ledger}, identity

            return store.transact(["admission"], update)

        class Provider:
            @contextmanager
            def session(self):
                with JevClient().session() as underlying:
                    count = 0

                    def call(payload, stage):
                        nonlocal count
                        if monotonic() >= deadline:
                            raise RuntimeError("Baseline deadline exhausted")
                        count += 1
                        path = folder / f"jev-{count:03}.json"
                        save(path, dict(stage=stage, request=payload))
                        reservation = dict(
                            jev_calls=1,
                            input_tokens=len(json.dumps(payload).encode()) + 512,
                            output_tokens=8192,
                        )
                        token = account(reservation)
                        result = underlying(payload, stage, deadline=deadline)
                        measured = dict(reservation)
                        measured.update({
                            k: n for k, n in result.get("usage", {}).items()
                            if k in {"input_tokens", "output_tokens"} and type(n) is int and n >= 0
                        })
                        account(measured, token)
                        save(path, dict(stage=stage, request=payload, response=result))
                        return result

                    yield call

        case = inputs[name]
        save(folder / "input.json", case)
        save(folder / "identity.json", dict(
            implementation=__import__("antagonist_api").__path__[0],
            evidence_class="fresh original-image argument pipeline; original RAG; real Jev/FRED",
        ))
        try:
            result = ArgumentPipeline(
                provider=Provider(), retriever=SeriesRetriever(deadline=deadline),
                observations=ObservationClient(
                    deadline=deadline, max_requests=16,
                    before_request=lambda: account({"fred_requests": 1}),
                ),
                ere_client=EREClient(None),
            ).analyze(
                case["source"]["text"], reference_date=case["reference_date"],
                time_zone=case["time_zone"],
            )
            save(folder / "result.json", result.model_dump(mode="json"))
            status = "completed"
        except Exception as error:
            save(folder / "error.json", dict(type=type(error).__name__))
            status = "failed"
        save(folder / "timing.json", dict(status=status, seconds=monotonic() - started))
        save(args.output / "admission-after.json", store.read("admission"))
        print(json.dumps(dict(case=name, status=status)), flush=True)

    for name in CASES:
        run_case(name)


if __name__ == "__main__":
    main()
