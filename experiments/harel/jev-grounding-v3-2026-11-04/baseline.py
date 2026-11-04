"""Run the unchanged production grounder against frozen actual retrieval contexts.

Run in `uv run --project ml --locked python`, separate from the Jev SDK env.
No network, provider, observations or labels enter grounding. Raw RAG and the
parser-augmented API candidate contexts are separate, explicitly named arms;
this adapter neither adds an expected series nor repairs an output from gold.
Grounder abstention, retrieval failure, unsupported canonicalization and runtime
error remain distinct. Predictions retain every alternative check reading.
"""
import argparse
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for source in (ROOT / "ml/src", ROOT / "packages/contracts/src"):
    if str(source) not in sys.path:
        sys.path.insert(0, str(source))

from antagonist_contracts import SeriesCandidate, TimeContext
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.grounding import ClaimGrounder, PARSER_VERSION
from dataset import canonicalize_claim, VERSION as CANONICAL_VERSION

GROUNDER = ClaimGrounder()


def evaluate_baseline(text, candidate_context, *, reference_date="2026-10-18", time_zone="UTC"):
    """Candidate list is exactly the exported list supplied to the other arm.

Latency excludes cold imports and the already measured retrieval. A fixed
analyzed_at/reference_date keeps temporal policy reproducible; these cases use
explicit dates. `raw_claim` records the unchanged production output. Errors are
never relabeled as safe abstention, even when the reference is an abstention.
"""
    begin = perf_counter()
    raw_claim = None
    try:
        candidates = [SeriesCandidate.model_validate(row) for row in candidate_context]
        if len({row.series_id for row in candidates}) != len(candidates):
            raise ValueError("Duplicate candidate series")
        anchor = date.fromisoformat(reference_date)
        context = TimeContext(analyzed_at=datetime.combine(anchor, datetime.min.time(), tzinfo=timezone.utc),
                              reference_date=anchor, time_zone=time_zone, reference_source="user_supplied")
        claim = GROUNDER.ground(text, candidates, context=context)
        raw_claim = claim.model_dump(mode="json")
        if claim.unresolved_fields:
            status = "abstained"
            prediction = {"status": "abstained", "readings": []}
            reason = claim.temporal_issue or "Unresolved fields: " + ", ".join(claim.unresolved_fields)
        else:
            try:
                prediction = canonicalize_claim(raw_claim, CATALOG["series"])
                status, reason = "grounded", None
            except (KeyError, ValueError, TypeError, ZeroDivisionError) as error:
                status, prediction, reason = "unrepresentable", None, type(error).__name__ + ": " + str(error)
    except Exception as error:
        status, prediction, reason = "error", None, type(error).__name__
    return {"status": status, "prediction": prediction, "raw_claim": raw_claim,
            "reason": reason, "latency_ms": (perf_counter() - begin) * 1000}


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", "--cases", dest="input", required=True, type=Path)
    parser.add_argument("--candidates", "--retrieval", dest="candidates", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--reference-date", default="2026-10-18")
    parser.add_argument("--time-zone", default="UTC")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Refusing to overwrite an immutable baseline output")
    cases = json.loads(args.input.read_bytes())
    if isinstance(cases, dict):
        cases = cases["cases"]
    if not cases or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Cases must be nonempty with unique IDs")
    export = json.loads(args.candidates.read_bytes())
    rows = export["results"]
    contexts = {row["id"]: row for row in rows}
    if len(contexts) != len(rows):
        raise ValueError("Duplicate retrieval export IDs")
    results = []
    for case in cases:
        row = contexts[case["id"]]
        text = row.get("query", row.get("text"))
        if text != case["text"]:
            raise ValueError("Retrieval query does not match case text for " + case["id"])
        if row.get("status") not in {None, "ok"}:
            result = {"status": "retrieval_error", "prediction": None, "raw_claim": None,
                      "reason": "Frozen retrieval row did not succeed", "latency_ms": None}
        else:
            result = evaluate_baseline(case["text"], row["candidate_context"],
                reference_date=case.get("reference_date", args.reference_date), time_zone=case.get("time_zone", args.time_zone))
        exact = result["status"] in {"grounded", "abstained"} and result["prediction"] in case.get("allowed_references", [case.get("expected")])
        results.append({"id": case["id"], "text": case["text"], "group": case.get("group"), "split": case.get("split"),
                        "candidate_ids": [c["series_id"] for c in row.get("candidate_context", [])],
                        "candidate_context_sha256": hashlib.sha256(json.dumps(row.get("candidate_context", []), sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest(),
                        **result, "exact": exact})
    report = {
        "parser_version": PARSER_VERSION, "canonical_version": CANONICAL_VERSION,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_sha256": _sha(args.input), "retrieval_sha256": _sha(args.candidates),
        "retrieval_mode": export.get("mode"), "retrieval_provenance": export.get("local_provenance"),
        "source_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): _sha(p) for p in (Path(__file__), HERE / "dataset.py", ROOT / "ml/src/antagonist_ml/inference/grounding.py", ROOT / "configs/catalog.yaml", ROOT / "configs/fred_catalog.json")},
        "results": results,
        "summary": {"cases": len(results), "exact": sum(r["exact"] for r in results),
                    "statuses": {s: sum(r["status"] == s for r in results) for s in sorted({r["status"] for r in results})}},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")
    print(json.dumps({"saved": str(args.output), **report["summary"]}))


if __name__ == "__main__":
    main()
