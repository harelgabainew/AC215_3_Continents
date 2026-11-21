"""Run a bounded, recorded Jev development experiment; never invoke FRED/ERE."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time

import bootstrap  # noqa: F401
from adapter import classify, validate_input, validate_output
from antagonist_api.extraction.jev_client import JevClient
from antagonist_ml.inference.argument_prompts import MODEL
from evaluate import write_report

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIMITS = {"seconds_per_discussion": 180, "calls_per_discussion": 16,
          "request_bytes_per_discussion": 350_000,
          "reported_tokens_per_discussion": 100_000}


class BudgetExceeded(RuntimeError):
    pass


def dump(path, value):
    with Path(path).open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze_sources(output):
    sources = sorted([p for p in HERE.iterdir() if p.is_file() and p.suffix in {".py", ".json", ".md"}])
    sources += [ROOT / name for name in (
        "services/api/src/antagonist_api/extraction/jev_client.py",
        "services/api/src/antagonist_api/errors.py",
        "ml/src/antagonist_ml/inference/argument_prompts.py",
        "packages/contracts/src/antagonist_contracts/argument.py",
        "services/api/uv.lock", "services/api/pyproject.toml")]
    result = {}
    for source in sources:
        relative = source.relative_to(ROOT)
        dest = output / "sources" / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        result[relative.as_posix()] = sha(dest)
    dump(output / "source-manifest.json", result)


def load_key():
    key = os.environ.get("JEV_API_KEY", "").strip()
    if not key and (ROOT / ".env").is_file():
        for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
            name, sep, value = line.removeprefix("export ").partition("=")
            if sep and name.strip() == "JEV_API_KEY":
                value = value.strip()
                key = value[1:-1] if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'" else value
                break
    if not key:
        raise ValueError("JEV_API_KEY is missing; configure the backend environment or root .env")
    return key


class RecordedCall:
    """One shared budget across post + comments, with no retries."""

    def __init__(self, session, output):
        self.session, self.output = session, output
        self.count = self.request_bytes = 0

    def __call__(self, request, stage):
        size = len(json.dumps(request, ensure_ascii=False).encode("utf-8"))
        if self.session.input_tokens + self.session.output_tokens > LIMITS["reported_tokens_per_discussion"]:
            raise BudgetExceeded("Reported token budget exhausted")
        if self.count >= LIMITS["calls_per_discussion"] or self.request_bytes + size > LIMITS["request_bytes_per_discussion"]:
            raise BudgetExceeded("Discussion request budget exhausted")
        self.count += 1
        self.request_bytes += size
        prefix = self.output / f"call-{self.count:02d}"
        dump(prefix.with_suffix(".request.json"), {"stage": stage, "request": request})
        started = time.monotonic()
        try:
            response = self.session(request, stage)
        except Exception as exc:
            dump(prefix.with_suffix(".error.json"), {"stage": stage, "error_type": type(exc).__name__,
                                                     "duration_seconds": round(time.monotonic() - started, 3)})
            raise
        dump(prefix.with_suffix(".response.json"), response)
        dump(prefix.with_suffix(".timing.json"), {"stage": stage,
             "duration_seconds": round(time.monotonic() - started, 3)})
        if self.session.input_tokens + self.session.output_tokens > LIMITS["reported_tokens_per_discussion"]:
            raise BudgetExceeded("Reported token budget exceeded; no further calls")
        return response


def run_case(case, client, output):
    directory = output / case["id"]
    directory.mkdir()
    # Only the allowlisted request is handed to inference. Expected labels never
    # enter the adapter or its request state, including on replay/test failures.
    discussion = case["input"]
    validate_input(discussion)
    dump(directory / "input.json", discussion)
    receipt = {"case_id": case["id"], "started_at": datetime.now(timezone.utc).isoformat(),
               "status": "error", "output": None, "usage": {"calls": 0, "input_tokens": 0, "output_tokens": 0}}
    started = time.monotonic()
    session = recorder = None
    try:
        with client.session() as session:
            recorder = RecordedCall(session, directory)
            receipt["output"] = classify(discussion, recorder)
            validate_output(discussion, receipt["output"])
            receipt["status"] = "ok"
    except Exception as exc:
        # Class only: no provider error text/headers, credentials, or URLs.
        receipt["error_type"] = type(exc).__name__
    finally:
        receipt["duration_seconds"] = round(time.monotonic() - started, 3)
        if session is not None:
            receipt["usage"] = {"calls": session.calls, "input_tokens": session.input_tokens,
                                "output_tokens": session.output_tokens,
                                "request_bytes": recorder.request_bytes if recorder else 0}
        dump(directory / "receipt.json", receipt)
    return receipt


def load_cases(selected=None):
    manifest = json.loads((HERE / "dataset-manifest.json").read_text(encoding="utf-8"))
    # Manifest format is deliberately explicit and independent of model output.
    if manifest.get("schema_version") != "discussion-dev-freeze-v1" or manifest.get("frozen_before_model_calls") is not True:
        raise ValueError("Missing pre-inference dataset freeze")
    if not isinstance(manifest.get("files"), dict) or set(manifest["files"]) != {"cases.json", "ANNOTATION_GUIDE.md"}:
        raise ValueError("Manifest must pin cases.json and ANNOTATION_GUIDE.md only")
    for name, digest in manifest["files"].items():
        expected_digest = digest["sha256"] if isinstance(digest, dict) else digest
        if sha(HERE / name) != expected_digest:
            raise ValueError("Frozen development dataset changed: " + name)
    document = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    cases = document["cases"]
    ids = [case["id"] for case in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate case IDs")
    if selected:
        if set(selected) - set(ids):
            raise ValueError("Unknown case selection")
        cases = [c for c in cases if c["id"] in selected]
    for case in cases:
        if not case["id"].replace("-", "").replace("_", "").isalnum():
            raise ValueError("Invalid case directory ID")
        validate_input(case["input"])
        sources = [case["input"]["main_post"], *case["input"]["comments"]]
        if {s["id"] for s in sources} != set(case["expected"]["items"]):
            raise ValueError("Expected labels must cover all sources")
        for source in sources:
            for claim in case["expected"]["items"][source["id"]]["claims"]:
                if not claim["text"] or claim["text"] not in source["text"]:
                    raise ValueError("Expected span is not present verbatim")
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Make paid external Jev calls; default is offline preflight")
    parser.add_argument("--output", type=Path, help="Fresh run directory; existing paths are rejected")
    parser.add_argument("--case", action="append", help="Select named case(s); default all frozen cases")
    args = parser.parse_args()
    cases = load_cases(args.case)
    print(f"Preflight passed: {len(cases)} frozen discussions; dataset SHA256 {sha(HERE / 'cases.json')}", flush=True)
    if not args.live:
        print("No provider calls. Add --live --output <fresh-directory> to run.")
        return
    if not args.output:
        parser.error("--live requires --output")
    key = load_key()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    freeze_sources(output)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    dump(output / "run-config.json", {"started_at": datetime.now(timezone.utc).isoformat(),
        "model": MODEL, "git_head": head, "python": platform.python_version(),
        "selected_cases": [c["id"] for c in cases], "limits": LIMITS,
        "dataset_sha256": sha(HERE / "cases.json"), "provider": "external Jev through existing API client",
        "execution": "local experimental runner; no production endpoint, FRED, ERE or case synthesis",
        "token_budget_note": "Reported-token cap stops subsequent calls; one call may cross it. Per-request deadline/response-size caps are enforced by the shared client."})
    logging.getLogger("httpx").setLevel(logging.WARNING)
    client = JevClient(api_key=key, budget_seconds=LIMITS["seconds_per_discussion"])
    receipts = []
    for i, case in enumerate(cases, 1):
        print(f"[{i}/{len(cases)}] {case['id']} running...", flush=True)
        receipt = run_case(case, client, output)
        receipts.append(receipt)
        print(f"  {receipt['status']}; {receipt['duration_seconds']}s; {receipt['usage']['calls']} calls", flush=True)
    summary = write_report(cases, receipts, output, validate_output)
    dump(output / "evidence-manifest.json", {p.relative_to(output).as_posix(): sha(p)
         for p in sorted(output.rglob("*")) if p.is_file()})
    print(json.dumps({"discussions": summary["discussions"], "dimensions": {
        k: {"correct_selected": v["correct_selected"], "total": v["total"]}
        for k, v in summary["dimensions"].items()}, "results": str(output)}, indent=2), flush=True)


if __name__ == "__main__":
    main()
