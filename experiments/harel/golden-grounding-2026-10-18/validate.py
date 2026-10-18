"""Recheck recorded scores, source/data integrity and offline tests; no provider writes."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from evidence import ROOT
from run import summarize

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((HERE / "results/03-verified-replay.json").read_text())
    baseline = json.loads((ROOT / report["archived_production_baseline"]["path"]).read_text())
    cases = list(map(json.loads, (ROOT / "golden_dataset/golden_claims.jsonl").read_text().splitlines()))
    checks = {"dataset_unchanged": digest(ROOT / "golden_dataset/golden_claims.jsonl") == report["dataset_sha256"] == baseline["dataset_sha256"],
              "gold_checks_unchanged": digest(ROOT / "golden_dataset/checks.jsonl") == baseline["checks_sha256"],
              "catalog_unchanged": digest(ROOT / "configs/fred_catalog.json") == report["catalog_sha256"],
              "evaluated_source_unchanged": all(digest(HERE / name) == value for name, value in report["source_sha256"].items()),
              "full_local_snapshots_unchanged": all(digest(HERE / "cache" / (m["series_id"] + ".json")) == m["sha256"] for m in report["evidence_manifest"]),
              "baseline_unchanged": digest(ROOT / report["archived_production_baseline"]["path"]) == report["archived_production_baseline"]["sha256"]}
    for name, variant in report["variants"].items():
        rows = variant["results"]
        checks[name + "_all_original_cases_in_order"] = [(r["id"], r["claim"], r["gold_label"]) for r in rows] == [(c["id"], c["claim"], c["label"]) for c in cases]
        checks[name + "_score_recomputes"] = summarize(rows) == variant["metrics"] and all(r["correct"] == (r["prediction"] == r["gold_label"]) for r in rows)
    checks["goal_at_least_60_percent"] = report["variants"]["compositional"]["metrics"]["exact_accuracy_percent"] >= 60
    probe = json.loads((HERE / "results/retrieval-probe.json").read_text())
    identity_keys = ("count", "chunk_count", "embedding_revision", "catalog_fingerprint", "document_version")
    checks["retrieval_runtime_identity_stable"] = all(probe["before"][k] == probe["after"][k] for k in identity_keys) and all(probe["before"]["reranker"][k] == probe["after"]["reranker"][k] for k in ("mode", "model_version", "policy_version", "available"))
    checks["no_tracked_production_or_dataset_edits"] = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "apps", "services", "ml", "configs", "golden_dataset", "docs", "infra"], cwd=ROOT).returncode == 0
    tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(HERE), "-p", "test_experiment.py", "-v"], capture_output=True, text=True)
    checks["offline_tests_pass"] = tests.returncode == 0
    lock = subprocess.run(["uv", "lock", "--check", "--project", str(HERE)], capture_output=True, text=True)
    checks["uv_lock_current"] = lock.returncode == 0
    output = HERE / "results/validation.json"
    if output.exists():
        raise SystemExit("Refusing to overwrite validation")
    output.write_text(json.dumps({"created_at": datetime.now(timezone.utc).isoformat(), "python": sys.version,
                                  "checks": checks, "test_output": tests.stdout + tests.stderr,
                                  "all_passed": all(checks.values())}, indent=2) + "\n")
    print(json.dumps(checks, indent=2))
    if not all(checks.values()):
        raise SystemExit("Validation failed")


if __name__ == "__main__":
    main()
