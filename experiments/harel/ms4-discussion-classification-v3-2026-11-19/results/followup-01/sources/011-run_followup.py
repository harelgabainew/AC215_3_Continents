"""Compare v2 and narrower post-v3 candidate v3b; original v3 evidence preserved."""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import logging
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time

import bootstrap  # noqa: F401
import adapter_v3b as candidate
from adapter_v3b import classify, validate_input, validate_output
from antagonist_api.extraction.jev_client import JevClient
from antagonist_ml.inference.argument_prompts import MODEL
from evaluate import write_report, score_case, summarize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASELINE = HERE.with_name("ms4-discussion-classification-v2-2026-11-19")
LEGACY = HERE.with_name("ms4-discussion-classification-2026-11-19")
LIMITS = {"seconds_per_discussion": 180, "calls_per_discussion": 20,
          "request_bytes_per_discussion": 700_000,
          "reported_tokens_per_discussion": 150_000}


class BudgetExceeded(RuntimeError):
    pass


def load_baseline():
    """Separate module globals; never swap v2 functions inside the v3 module."""
    spec = importlib.util.spec_from_file_location("discussion_baseline_v2", BASELINE / "adapter.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def dump(path, value):
    with Path(path).open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze_sources(output):
    sources = sorted([p for p in HERE.iterdir() if p.is_file() and p.suffix in {".py", ".json", ".md"}])
    sources += sorted(p for p in BASELINE.iterdir() if p.is_file() and p.suffix in {".py", ".json", ".md"})
    sources += [LEGACY / name for name in ("cases.json", "ANNOTATION_GUIDE.md", "dataset-manifest.json")]
    sources += [ROOT / name for name in (
        "services/api/src/antagonist_api/extraction/jev_client.py",
        "services/api/src/antagonist_api/errors.py",
        "ml/src/antagonist_ml/inference/argument_prompts.py",
        "packages/contracts/src/antagonist_contracts/argument.py",
        "services/api/uv.lock", "services/api/pyproject.toml")]
    result, snapshot_paths = {}, {}
    for index, source in enumerate(sources):
        relative = source.relative_to(ROOT)
        # Avoid duplicating the long Windows checkout path inside each snapshot.
        # Retain a reversible source-path map alongside content hashes.
        dest = output / "sources" / f"{index:03d}-{source.name}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        result[relative.as_posix()] = sha(dest)
        snapshot_paths[relative.as_posix()] = dest.relative_to(output).as_posix()
    dump(output / "source-manifest.json", result)
    dump(output / "source-paths.json", snapshot_paths)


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


def run_case(case, client, output, implementation=None):
    implementation = implementation or candidate
    directory = output / case["id"]
    directory.mkdir()
    # Only the allowlisted request is handed to inference. Expected labels never
    # enter the adapter or its request state, including on replay/test failures.
    discussion = case["input"]
    implementation.validate_input(discussion)
    dump(directory / "input.json", discussion)
    receipt = {"case_id": case["id"], "started_at": datetime.now(timezone.utc).isoformat(),
               "status": "error", "output": None, "usage": {"calls": 0, "input_tokens": 0, "output_tokens": 0}}
    started = time.monotonic()
    session = recorder = None
    try:
        with client.session() as session:
            recorder = RecordedCall(session, directory)
            receipt["output"] = implementation.classify(discussion, recorder)
            implementation.validate_output(discussion, receipt["output"])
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


def load_cases(selected=None, directory=None):
    directory = directory or HERE
    manifest = json.loads((directory / "dataset-manifest.json").read_text(encoding="utf-8"))
    # Manifest format is deliberately explicit and independent of model output.
    if manifest.get("schema_version") != "discussion-dev-freeze-v1" or manifest.get("frozen_before_model_calls") is not True:
        raise ValueError("Missing pre-inference dataset freeze")
    if not isinstance(manifest.get("files"), dict) or set(manifest["files"]) != {"cases.json", "ANNOTATION_GUIDE.md"}:
        raise ValueError("Manifest must pin cases.json and ANNOTATION_GUIDE.md only")
    for name, digest in manifest["files"].items():
        expected_digest = digest["sha256"] if isinstance(digest, dict) else digest
        if sha(directory / name) != expected_digest:
            raise ValueError("Frozen development dataset changed: " + name)
    document = json.loads((directory / "cases.json").read_text(encoding="utf-8"))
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


def write_comparison(cases, receipts, implementations, groups, output):
    if not cases or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Comparison requires unique nonempty cases")
    if set(receipts) != set(implementations) or set(groups) != {c["id"] for c in cases}:
        raise ValueError("Comparison variants and case groups must match inputs")
    for records in receipts.values():
        if not isinstance(records, list) or any(not isinstance(r, dict) or not isinstance(r.get("case_id"), str) for r in records):
            raise ValueError("Invalid paired receipts")
        ids = [r["case_id"] for r in records]
        if len(ids) != len(set(ids)) or set(ids) != {c["id"] for c in cases}:
            raise ValueError("Every variant must cover all cases exactly once")
    summaries, scores = {}, {}
    ordered_receipts = {}
    for variant, implementation in implementations.items():
        summaries[variant] = write_report(cases, receipts[variant], output / variant, implementation.validate_output)
        by_id = {r["case_id"]: r for r in receipts[variant]}
        ordered_receipts[variant] = [by_id[c["id"]] for c in cases]
        scores[variant] = [score_case(c, by_id[c["id"]], implementation.validate_output) for c in cases]
    grouped = {}
    for group in sorted(set(groups.values())):
        indexes = [i for i, c in enumerate(cases) if groups[c["id"]] == group]
        grouped[group] = {variant: summarize([scores[variant][i] for i in indexes],
                                             [ordered_receipts[variant][i] for i in indexes]) for variant in implementations}
    transitions = {}
    if set(implementations) == {"v2", "v3b"}:
        for field in ("stance", "relevance", "content_types", "inflammatory_present"):
            counts = {"both_correct": 0, "v3b_only_correct": 0, "v2_only_correct": 0, "neither_correct": 0}
            for before, after in zip(scores["v2"], scores["v3b"]):
                for b, a in zip(before["items"], after["items"]):
                    if field not in b["fields"]:
                        continue
                    left, right = b["fields"][field]["correct"], a["fields"][field]["correct"]
                    key = "both_correct" if left and right else "v3b_only_correct" if right else "v2_only_correct" if left else "neither_correct"
                    counts[key] += 1
            transitions[field] = counts
    comparison = {"evidence_class": "paired development comparison; same authored inputs/labels; not independent acceptance",
                  "groups": grouped, "overall": summaries, "comment_field_transitions": transitions,
                  "warning": "Post-v3 development follow-up using known frozen cases. Correct-selected includes tentative choices. No holdout, significance or calibration claim. No human adjudication of labels."}
    dump(output / "comparison.json", comparison)
    return comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Make paid external Jev calls; default is offline preflight")
    parser.add_argument("--output", type=Path, help="Fresh run directory; existing paths are rejected")
    parser.add_argument("--case", action="append", help="Select named case(s); default all frozen cases")
    parser.add_argument("--dataset", choices=("legacy", "contrast", "targeted", "all"), default="all")
    parser.add_argument("--variants", nargs="+", choices=("v2", "v3b"), default=["v2", "v3b"])
    args = parser.parse_args()
    groups, cases = {}, []
    for label, directory in (("legacy", LEGACY), ("contrast", BASELINE), ("targeted", HERE)):
        if args.dataset not in (label, "all"):
            continue
        loaded = load_cases(directory=directory)
        groups.update({c["id"]: label for c in loaded})
        cases.extend(loaded)
    if args.case:
        if set(args.case) - {c["id"] for c in cases}:
            parser.error("Unknown selected case for dataset")
        cases = [c for c in cases if c["id"] in args.case]
    groups = {c["id"]: groups[c["id"]] for c in cases}
    if len(set(args.variants)) != len(args.variants):
        parser.error("Duplicate variants")
    implementations = {v: load_baseline() if v == "v2" else candidate for v in args.variants}
    original_sources = json.loads((BASELINE / "results/paired-01/source-manifest.json").read_text(encoding="utf-8"))
    original_adapter = (BASELINE / "adapter.py").relative_to(ROOT).as_posix()
    if sha(BASELINE / "adapter.py") != original_sources[original_adapter]:
        raise ValueError("Baseline adapter differs from original v2 run")
    print(f"Preflight passed: {len(cases)} frozen discussions x {len(implementations)} variants; new dataset SHA256 {sha(HERE / 'cases.json')}", flush=True)
    if not args.live:
        print("No provider calls. Add --live --output <fresh-directory> to run.")
        return
    if not args.output:
        parser.error("--live requires --output")
    output = args.output.resolve()
    if output == HERE or not output.is_relative_to(HERE):
        parser.error("All run output must be inside this v3 experiment folder")
    key = load_key()
    output.mkdir(parents=True, exist_ok=False)
    freeze_sources(output)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    dump(output / "run-config.json", {"started_at": datetime.now(timezone.utc).isoformat(),
        "model": MODEL, "git_head": head, "python": platform.python_version(),
        "selected_cases": [c["id"] for c in cases], "limits": LIMITS,
        "dataset_sha256": {"legacy": sha(LEGACY / "cases.json"), "contrast": sha(BASELINE / "cases.json"), "targeted": sha(HERE / "cases.json")},
        "case_groups": groups, "versions": {v: m.VERSION for v, m in implementations.items()},
        "execution_order": "Alternate variant order by case index; no automatic retries or outcome-based exclusions",
        "budget_change": "Both follow-up variants use three calls per positive-count source. The ceilings remain those of the preceding v3 experiment for comparability: 20 calls, 700000 request bytes, 150000 reported tokens, 180 seconds.",
        "selection_context": "Narrower candidate designed after observing v3 review/context regressions. Same frozen development cases, not fresh acceptance data.",
        "provider": "external Jev through existing API client",
        "execution": "local experimental runner; no production endpoint, FRED, ERE or case synthesis",
        "token_budget_note": "Reported-token cap stops subsequent calls; one call may cross it. Per-request deadline/response-size caps are enforced by the shared client."})
    logging.getLogger("httpx").setLevel(logging.WARNING)
    client = JevClient(api_key=key, budget_seconds=LIMITS["seconds_per_discussion"])
    receipts = {v: [] for v in implementations}
    for variant in implementations:
        (output / variant).mkdir()
    for i, case in enumerate(cases, 1):
        order = list(implementations) if i % 2 else list(reversed(implementations))
        for variant in order:
            print(f"[{i}/{len(cases)}] {case['id']} {variant} running...", flush=True)
            receipt = run_case(case, client, output / variant, implementations[variant])
            receipts[variant].append(receipt)
            print(f"  {receipt['status']}; {receipt['duration_seconds']}s; {receipt['usage']['calls']} calls", flush=True)
    comparison = write_comparison(cases, receipts, implementations, groups, output)
    dump(output / "evidence-manifest.json", {p.relative_to(output).as_posix(): sha(p)
         for p in sorted(output.rglob("*")) if p.is_file()})
    print(json.dumps({"variants": {variant: {"discussions": summary["discussions"], "dimensions": {
        k: {"correct_selected": v["correct_selected"], "total": v["total"]}
        for k, v in summary["dimensions"].items()}} for variant, summary in comparison["overall"].items()},
        "results": str(output)}, indent=2), flush=True)


if __name__ == "__main__":
    main()
