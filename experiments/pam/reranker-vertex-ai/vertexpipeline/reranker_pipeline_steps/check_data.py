"""Validate frozen inputs once, before scheduling the six expensive trainers."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

from . import common

MAX_EXCLUDED = 0.30
MAX_SERIES = 0.03
MIN_FAMILY, MAX_FAMILY = 0.08, 0.25
FAMILIES = {"labor", "prices", "output", "rates", "other", "money", "trade"}
MIN_ADDITIONS = 0.05


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def production(releases):
    """Only a confirmed pointer with a matching publication can be a baseline."""
    pointer = releases / "current.json"
    if not pointer.exists():
        return None
    current = json.loads(pointer.read_text(encoding="utf-8"))
    job = current["pipeline_job"]
    if not re.fullmatch("[a-z0-9][a-z0-9-]{0,127}", job) or not re.fullmatch(
        "cross-encoder-[a-f0-9]{16}", current["model_version"]
    ) or not re.fullmatch("[a-f0-9]{64}", current["manifest_sha256"]):
        raise common.StepError("Malformed production release", code="invalid_production")
    receipt = json.loads((releases / "published" / f"{job}.json").read_text(encoding="utf-8"))
    if receipt != {**current, "status": "confirmed"} or current["prefix"] != current["model_version"]:
        raise common.StepError("Unconfirmed production release", code="invalid_production")
    return current


def inspect_rows(rows, training, evaluation):
    if not training or not evaluation:
        raise common.StepError("Empty training or evaluation set", code="empty_split")
    excluded = 1 - (len(training) + len(evaluation)) / len(rows)
    texts = [" ".join(r["text"].casefold().split()) for r in training]
    families = Counter(r["family"] for r in training)
    series = Counter(r["relevant_series_ids"][0] for r in training)
    duplicates = len(training) - len(set(texts))
    if excluded > MAX_EXCLUDED + 1e-12 or duplicates or "" in texts:
        raise common.StepError(f"Excluded {excluded:.2%}, duplicate texts {duplicates}. Check training data.",
                               code="data_quality")
    if (set(families) != FAMILIES or max(series.values()) / len(training) > MAX_SERIES
            or any(not MIN_FAMILY <= n / len(training) <= MAX_FAMILY for n in families.values())):
        raise common.StepError("Training series or family mix outside reviewed bounds", code="data_balance")
    return {"total": len(rows), "training": len(training), "evaluation": len(evaluation),
            "excluded_fraction": excluded, "duplicate_texts": duplicates, "family_counts": dict(families),
            "largest_series_fraction": max(series.values()) / len(training)}


def snapshot(min_gain):
    from train_reranker import HERE, SOURCE, Corpus, prepare_rows, read_rows

    data = SOURCE / "data/development.jsonl"
    manifest = json.loads(data.with_name("manifest.json").read_text(encoding="utf-8"))
    if not manifest.get("development_sha256"):
        raise common.StepError("Missing frozen data checksum", code="missing_checksum")
    training, evaluation, excluded = prepare_rows(data, Corpus())
    stats = inspect_rows(read_rows([data]), training, evaluation)
    root = HERE.parents[2]
    steps = Path(__file__).parent
    recipe = [
        HERE / "train_reranker.py", HERE / "uv.lock", HERE / "pyproject.toml", SOURCE / "retrieval.py",
        root / "ml/src/antagonist_ml/catalog.py", root / "configs/catalog.yaml", root / "configs/fred_catalog.json",
        root / "configs/chunking_policy.yaml", root / "configs/fred_catalog_schema.py", root / "services/rag_api/catalog.py",
        root / "services/rag_api/chunking.py", root / "services/rag_api/cleaning.py",
        *(steps / name for name in ("runs.py", "train.py", "check_data.py", "compare.py", "gate.py")),
    ]
    return {"stats": stats, "training_rows": {row["id"]: digest(row) for row in training},
            "evaluation": digest(evaluation), "data_sha256": manifest["development_sha256"],
            "recipe": digest([min_gain, sorted(excluded), *[hashlib.sha256(p.read_bytes()).hexdigest() for p in recipe]])}


def decide(previous, inputs):
    if previous is None or any(previous[k] != inputs[k] for k in ("recipe", "evaluation")):
        return "train"
    old, new = previous["training_rows"], inputs["training_rows"]
    if old == new and previous["data_sha256"] == inputs["data_sha256"]:
        return "unchanged"
    # Accumulate only small append-only additions. Always process fixes,
    # deletions, reordered data or revised evaluation cases.
    if old.items() < new.items() and (len(new) - len(old)) / len(old) < MIN_ADDITIONS:
        return "defer_additions"
    return "train"


def main(argv=None):
    parser = argparse.ArgumentParser()
    for option in ("runs-root", "job-name", "releases-root", "decision-path"):
        parser.add_argument("--" + option, required=True)
    parser.add_argument("--run-kind", choices=["smoke", "full"], required=True)
    parser.add_argument("--min-mrr-gain", type=float, required=True)
    args = parser.parse_args(argv)
    log = common.setup_logging("check-data", args.job_name)

    def body():
        job, uri = common.job_dir(args.runs_root, args.job_name)
        releases = Path(common.fuse_path(args.releases_root, "releases_root"))
        inputs = snapshot(args.min_mrr_gain)
        active = production(releases) if args.run_kind == "full" else None
        previous = None
        if active:
            baseline = releases / "validated" / (active["manifest_sha256"] + ".json")
            if baseline.exists():
                previous = json.loads(baseline.read_text(encoding="utf-8"))
        decision = decide(previous, inputs)
        output = Path(job) / "check-data"
        output.mkdir(parents=True, exist_ok=False)
        record = {"decision": decision, "inputs": inputs, "production": active}
        (output / "inputs.json").write_text(json.dumps(record, sort_keys=True), encoding="utf-8")
        log.info("data_checked", extra={"decision": decision, "input_uri": uri + "/check-data/inputs.json",
                                       **inputs["stats"]})
        Path(args.decision_path).parent.mkdir(parents=True, exist_ok=True)
        Path(args.decision_path).write_text(decision, encoding="utf-8")
        return 0

    return common.run_step(log, {"run_kind": args.run_kind}, body)


if __name__ == "__main__":
    sys.exit(main())
