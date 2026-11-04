"""Freeze inputs, run a bounded live comparison, and score without gold in prompts.

Baseline execution deliberately uses the separate, existing ML environment.
Run directories are immutable: select a new name to repeat an experiment.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics
import subprocess
from time import perf_counter, sleep

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASELINE_COMMIT = "fceab5bce295de04a3efca221a276cfe4fdb3c6c"
SLOTS = ("series_id", "period_a", "period_b", "operator", "claimed_quantity", "claimed_quantity_unit")


def sha256(path):
    # Match repository text across Windows CRLF and Linux LF checkouts.
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def write_new(path, value, secret=None):
    encoded = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if secret and secret in encoded:
        raise ValueError("Refusing to serialize a credential")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)


def exact(expected, result):
    if expected is None:
        # Infrastructure/schema failures must never get credit as safe abstention.
        return result["status"] == "abstained" and result["prediction"] is None
    return result["status"] == "grounded" and result["prediction"] == expected


def error_status(error):
    # SDK 0.7.5 uses .status; some other HTTP clients use .status_code.
    return getattr(error, "status", getattr(error, "status_code", None))


def candidate_coverage(expected, request):
    if expected is None:
        return None
    state = request["state"]
    dates = {r["date"] for r in state["date_candidates"].values()}
    available = expected["series_id"] in state["series_candidates"] and all(expected[k] in dates for k in ("period_a", "period_b"))
    if expected["claimed_quantity"] is not None:
        available = available and expected["claimed_quantity"] in {r["decimal"] for r in state["quantity_candidates"].values()}
        available = available and expected["claimed_quantity_unit"] in {r["unit"] for r in state["unit_candidates"].values()}
    return bool(available)


def percentile(values, p):
    if not values:
        return None
    values = sorted(values)
    index = (len(values) - 1) * p
    lo = int(index)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (index - lo)


def metrics(cases, outputs):
    if len(cases) != len(outputs):
        raise ValueError("Every input must have an outcome, including failed or unattempted calls")
    positive = [(c, r) for c, r in zip(cases, outputs) if c["expected"] is not None]
    negative = [(c, r) for c, r in zip(cases, outputs) if c["expected"] is None]
    accepted = [(c, r) for c, r in zip(cases, outputs) if r["status"] == "grounded"]
    correct_positive = sum(exact(c["expected"], r) for c, r in positive)
    latencies = [r["latency_ms"] for r in outputs if r.get("latency_ms") is not None]
    return {
        "cases": len(cases), "positive_cases": len(positive), "negative_cases": len(negative),
        "exact_correct": sum(exact(c["expected"], r) for c, r in zip(cases, outputs)),
        "positive_exact_correct": correct_positive,
        "positive_accepted": sum(r["status"] == "grounded" for _, r in positive),
        "negative_correct_abstentions": sum(exact(None, r) for _, r in negative),
        "false_acceptances": sum(r["status"] == "grounded" for _, r in negative),
        "accepted_precision": correct_positive / len(accepted) if accepted else None,
        "status_counts": dict(Counter(r["status"] for r in outputs)),
        "slot_correct_over_all_positives": {
            slot: sum(r["status"] == "grounded" and r["prediction"].get(slot) == c["expected"][slot]
                      for c, r in positive) for slot in SLOTS
        },
        "latency_ms": {"samples": len(latencies), "median": statistics.median(latencies) if latencies else None,
                       "p95": percentile(latencies, 0.95), "total": sum(latencies)},
    }


def prepare(directory):
    directory.mkdir(parents=True, exist_ok=False)
    cases = []
    sources = [("regression", ROOT / "ml/data/evaluation/grounding_development.json"),
               ("paraphrase", HERE / "paraphrases.json")]
    for group, path in sources:
        for row in json.loads(path.read_text(encoding="utf-8")):
            cases.append({**row, "group": group})
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Input IDs must be unique")
    write_new(directory / "cases.json", cases)
    write_new(directory / "input-provenance.json", {
        "baseline_commit": BASELINE_COMMIT,
        "inputs_lf_sha256": {str(path.relative_to(ROOT)).replace("\\", "/"): sha256(path) for _, path in sources},
        "cases_semantic_sha256": canonical_hash(cases),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    })
    print(json.dumps({"prepared_cases": len(cases), "directory": str(directory)}))


def run(directory):
    from jev_adapter import build_request, interpret_response
    from probe import MODEL, client, load_key

    if any((directory / name).exists() for name in ("frozen-protocol.json", "requests.json", "responses", "results.json", "summary.json")):
        raise ValueError("This run was already started; choose a new directory")
    cases = json.loads((directory / "cases.json").read_text(encoding="utf-8"))
    baseline = json.loads((directory / "baseline.json").read_text(encoding="utf-8"))
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", c["id"]) for c in cases):
        raise ValueError("Case IDs must be safe filename components")
    for field, path in (("input_sha256", directory / "cases.json"), ("adapter_sha256", HERE / "baseline.py")):
        if baseline[field] != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError("Baseline export provenance differs from current inputs/code")
    if [(c["id"], c["text"]) for c in cases] != [(r["id"], r["text"]) for r in baseline["results"]]:
        raise ValueError("Baseline inputs differ from live comparison inputs")
    provenance = json.loads((directory / "input-provenance.json").read_text(encoding="utf-8"))
    if canonical_hash(cases) != provenance["cases_semantic_sha256"]:
        raise ValueError("Prepared inputs changed")
    git = shutil.which("git.exe") or shutil.which("git")
    head = subprocess.check_output([git, "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    baseline_paths = ["ml/src", "packages/contracts", "configs", "ml/uv.lock"]
    dirty = subprocess.check_output([git, "status", "--porcelain", "--", *baseline_paths], cwd=ROOT, text=True)
    changed = subprocess.run([git, "diff", "--quiet", BASELINE_COMMIT, "--", *baseline_paths], cwd=ROOT).returncode
    if changed or dirty:
        raise ValueError("Baseline source checkout is no longer the pinned clean implementation")
    # Explicit boundary: reference labels and baseline predictions never enter this call.
    requests = [build_request(c["text"], baseline["candidate_context"]) for c in cases]
    frozen = {
        **provenance, "requested_model": MODEL, "sdk": "typesafe-sdk==0.7.5", "retries": 0,
        "verified_source_commit": head, "baseline_parser": baseline["parser_version"],
        "baseline_export_lf_sha256": sha256(directory / "baseline.json"),
        "candidate_context_sha256": canonical_hash(baseline["candidate_context"]),
        "protocol": json.loads((HERE / "protocol.json").read_text(encoding="utf-8")),
        "experiment_files_lf_sha256": {name: sha256(HERE / name) for name in
            ("jev_adapter.py", "baseline.py", "evaluate.py", "probe.py", "protocol.json", "paraphrases.json", "uv.lock")},
        "request_sha256": {c["id"]: canonical_hash(r) for c, r in zip(cases, requests)},
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    secret = load_key()
    write_new(directory / "frozen-protocol.json", frozen, secret)
    write_new(directory / "requests.json", requests, secret)
    results = []
    fatal = None
    with client() as api:
        for case, request in zip(cases, requests):
            if fatal:
                row = {"id": case["id"], "status": "not_attempted", "prediction": None,
                       "reason": fatal, "latency_ms": None}
            else:
                started = perf_counter()
                payload = None
                try:
                    payload = api.system_one(**request).model_dump(mode="json")
                    elapsed = (perf_counter() - started) * 1000
                    interpreted = interpret_response(payload, request) if payload.get("model") == MODEL else {
                        "status": "invalid_response", "prediction": None, "reason": "Returned model differs from pinned model"}
                    row = {"id": case["id"], **interpreted,
                           "latency_ms": elapsed, "response": payload}
                except Exception as exc:
                    code = error_status(exc)
                    row = {"id": case["id"], "status": "error", "prediction": None,
                           "reason": type(exc).__name__, "http_status": code,
                           "latency_ms": (perf_counter() - started) * 1000}
                    if payload is not None:
                        row["response"] = payload
                    if code in {401, 402, 403, 429}:
                        fatal = f"Stopped after provider HTTP {code}; remaining cases not attempted"
                # Never log exception messages/headers or key; write each result durably.
                sleep(0.1)
            write_new(directory / "responses" / (case["id"] + ".json"), row, secret)
            results.append(row)
            print(json.dumps({"completed": len(results), "total": len(cases), "id": case["id"], "status": row["status"]}), flush=True)

    report = {"provenance": frozen, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
              "candidate_context": baseline["candidate_context"], "cases": []}
    for c, b, j, request in zip(cases, baseline["results"], results, requests):
        report["cases"].append({**c, "baseline": b, "jev": j,
                               "gold_values_available_in_candidates": candidate_coverage(c["expected"], request),
                               "baseline_exact": exact(c["expected"], b), "jev_exact": exact(c["expected"], j)})
    summary = {"groups": {}}
    for group in ("regression", "paraphrase"):
        indexes = [i for i, c in enumerate(cases) if c["group"] == group]
        selected = [cases[i] for i in indexes]
        summary["groups"][group] = {"baseline": metrics(selected, [baseline["results"][i] for i in indexes]),
                                    "jev": metrics(selected, [results[i] for i in indexes])}
        available = [i for i in indexes if candidate_coverage(cases[i]["expected"], requests[i])]
        summary["groups"][group]["candidate_coverage"] = {
            "positives_with_all_gold_values_available": len(available),
            "jev_exact_given_available": sum(exact(cases[i]["expected"], results[i]) for i in available),
        }
    summary["live_usage"] = {
        "calls_attempted": sum(r["status"] != "not_attempted" for r in results),
        "responses_received": sum("response" in r for r in results),
        "responses_missing_usage": sum(r.get("response", {}).get("usage", {}).get("input_tokens") is None for r in results if "response" in r),
        "input_tokens_reported": sum((r.get("response", {}).get("usage") or {}).get("input_tokens", 0) or 0 for r in results),
        "output_tokens_reported": sum((r.get("response", {}).get("usage") or {}).get("output_tokens", 0) or 0 for r in results),
        "models_returned": sorted({r["response"]["model"] for r in results if "response" in r}),
        "probe_excluded": True,
    }
    summary["live_usage"]["estimated_input_cost_usd"] = summary["live_usage"]["input_tokens_reported"] * 0.042 / 1_000_000
    summary["cost_note"] = "Estimate from published model price, not a provider invoice. Failed calls may omit usage."
    report["summary"] = summary
    write_new(directory / "results.json", report, secret)
    write_new(directory / "summary.json", summary, secret)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "run"])
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.directory)
    else:
        run(args.directory)
