"""Replay the recorded comparison using only the standard library, offline.

Checks frozen source/input hashes, requests, response interpretation, baseline
export integrity and scoring. It does not import baseline.py/probe.py, load keys,
call a provider, rerun the production parser or prove provider authenticity.
"""

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FROZEN_FILES = {
    "jev_adapter.py", "baseline.py", "evaluate.py", "probe.py",
    "protocol.json", "paraphrases.json", "uv.lock",
}
INPUTS = {
    "regression": "ml/data/evaluation/grounding_development.json",
    "paraphrase": "experiments/harel/jev-grounding-2026-11-04/paraphrases.json",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    def reject_constant(value):
        raise ValueError("Non-finite JSON number")
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=reject_constant)


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def same(actual, expected, location):
    """Exact structural checks; tolerate only platform float-summation noise."""
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and actual.keys() == expected.keys(), location + ": fields differ")
        for key in expected:
            same(actual[key], expected[key], location + "." + key)
    elif isinstance(expected, list):
        require(isinstance(actual, list) and len(actual) == len(expected), location + ": lengths differ")
        for index, (a, b) in enumerate(zip(actual, expected)):
            same(a, b, f"{location}[{index}]")
    elif isinstance(expected, float):
        require(type(actual) in (int, float) and math.isfinite(actual)
                and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-9), location + ": values differ")
    else:
        require(type(actual) is type(expected) and actual == expected, location + ": values differ")


def load_local(name):
    spec = importlib.util.spec_from_file_location("recorded_" + name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(path):
    report = read_json(path)
    provenance = report["provenance"]
    hashes = provenance["experiment_files_lf_sha256"]
    require(set(hashes) == FROZEN_FILES, "Frozen source manifest differs")
    for name, expected in hashes.items():
        require(file_hash(HERE / name) == expected, "Frozen source changed: " + name)
    require(set(provenance["inputs_lf_sha256"]) == set(INPUTS.values()), "Input manifest differs")
    for name, expected in provenance["inputs_lf_sha256"].items():
        require(file_hash(ROOT / name) == expected, "Input changed: " + name)

    # Both modules are stdlib-only at import; their exact source was checked above.
    evaluator, adapter = load_local("evaluate"), load_local("jev_adapter")
    protocol = read_json(HERE / "protocol.json")
    same(provenance["protocol"], protocol, "protocol")
    require(provenance["requested_model"] == protocol["model"] == "jev-1.14.0", "Model pin differs")
    require(provenance["sdk"] == protocol["sdk"] == "typesafe-sdk==0.7.5", "SDK pin differs")
    require(provenance["retries"] == 0, "Retry policy differs")
    require(provenance["baseline_commit"] == evaluator.BASELINE_COMMIT, "Baseline commit differs")

    sources = [dict(row, group=group) for group, name in INPUTS.items() for row in read_json(ROOT / name)]
    cases = report["cases"]
    require(len(sources) == len(cases) == 60, "Expected exactly 60 cases")
    require(Counter(c["group"] for c in cases) == {"regression": 30, "paraphrase": 30}, "Group sizes differ")
    ids = [c["id"] for c in cases]
    require(len(set(ids)) == 60 and ids == [c["id"] for c in sources], "Case IDs/order differ")
    require(evaluator.canonical_hash(sources) == provenance["cases_semantic_sha256"], "Prepared cases changed")
    context = report["candidate_context"]
    require(evaluator.canonical_hash(context) == provenance["candidate_context_sha256"], "Candidate context changed")
    require(set(provenance["request_sha256"]) == set(ids), "Request IDs differ")

    requests = []
    for source, case in zip(sources, cases):
        same({k: case[k] for k in source}, source, case["id"] + ".source")
        baseline, jev = case["baseline"], case["jev"]
        require(baseline["id"] == jev["id"] == case["id"], "Nested result ID differs")
        require(baseline["text"] == case["text"], "Baseline text differs")
        require(baseline["raw_claim"]["claim_text"] == case["text"], "Baseline claim text differs")
        require(baseline["raw_claim"]["parser_version"] == provenance["baseline_parser"], "Parser version differs")
        request = adapter.build_request(case["text"], context)
        requests.append(request)
        require(evaluator.canonical_hash(request) == provenance["request_sha256"][case["id"]], "Request changed: " + case["id"])
        response = jev["response"]
        require(response["model"] == provenance["requested_model"], "Returned model differs")
        decoded = adapter.interpret_response(response, request)
        same({k: jev[k] for k in decoded}, decoded, case["id"] + ".decoded")
        for method in ("baseline", "jev"):
            same(case[method + "_exact"], evaluator.exact(case["expected"], case[method]), case["id"] + "." + method + "_exact")
            latency = case[method]["latency_ms"]
            require(type(latency) in (float, int) and math.isfinite(latency) and latency >= 0, "Invalid latency")
        same(case["gold_values_available_in_candidates"], evaluator.candidate_coverage(case["expected"], request), case["id"] + ".coverage")
        for field in ("input_tokens", "output_tokens"):
            require(type(response["usage"][field]) is int and response["usage"][field] >= 0, "Invalid token usage")

    # Reconstruct the export's original LF JSON serialization without baseline imports.
    source_bytes = (json.dumps(sources, indent=2, ensure_ascii=False) + "\n").encode()
    baseline_export = {
        "parser_version": provenance["baseline_parser"],
        "input_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "adapter_sha256": hashes["baseline.py"],
        "candidate_context": context,
        "results": [c["baseline"] for c in cases],
    }
    export_bytes = (json.dumps(baseline_export, indent=2, ensure_ascii=False) + "\n").encode()
    require(hashlib.sha256(export_bytes).hexdigest() == provenance["baseline_export_lf_sha256"], "Baseline export changed")

    groups = {}
    for group in INPUTS:
        indexes = [i for i, c in enumerate(cases) if c["group"] == group]
        selected = [cases[i] for i in indexes]
        groups[group] = {method: evaluator.metrics(selected, [c[method] for c in selected]) for method in ("baseline", "jev")}
        available = [i for i in indexes if evaluator.candidate_coverage(cases[i]["expected"], requests[i])]
        groups[group]["candidate_coverage"] = {
            "positives_with_all_gold_values_available": len(available),
            "jev_exact_given_available": sum(evaluator.exact(cases[i]["expected"], cases[i]["jev"]) for i in available),
        }
    same(report["summary"]["groups"], groups, "summary.groups")
    rows = [c["jev"] for c in cases]
    usage = {
        "calls_attempted": sum(r["status"] != "not_attempted" for r in rows),
        "responses_received": len(rows),
        "responses_missing_usage": 0,
        "input_tokens_reported": sum(r["response"]["usage"]["input_tokens"] for r in rows),
        "output_tokens_reported": sum(r["response"]["usage"]["output_tokens"] for r in rows),
        "models_returned": sorted({r["response"]["model"] for r in rows}),
        "probe_excluded": True,
    }
    require(usage["calls_attempted"] == 60, "The recorded comparison did not attempt all 60 cases")
    usage["estimated_input_cost_usd"] = usage["input_tokens_reported"] * 0.042 / 1_000_000
    same(report["summary"]["live_usage"], usage, "summary.live_usage")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=HERE / "results/first-comparison.json")
    args = parser.parse_args()
    try:
        verify(args.evidence)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as error:
        print("FAIL:", error)
        return 1
    print("PASS: 60 cases; frozen hashes, requests, decoding, scores and usage verified offline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
