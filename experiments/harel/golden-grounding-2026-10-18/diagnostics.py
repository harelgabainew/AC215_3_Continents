"""New date/threshold mutations with real observations; not an independent benchmark."""

from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path

from evidence import Evidence, ROOT
from grounding import Grounder
from run import analyze, summarize

HERE = Path(__file__).resolve().parent


def main():
    catalog = {s["id"]: s for s in json.loads((ROOT / "configs/fred_catalog.json").read_text())["series"]}
    evidence = Evidence(catalog)
    grounder = Grounder(catalog)
    topics = [("unemployment rate", "UNRATE", "2018-05-01", "2018-06-01", "May 2018", "June 2018", "in"),
              ("labor force participation rate", "CIVPART", "2018-05-01", "2018-06-01", "May 2018", "June 2018", "in"),
              ("consumer sentiment", "UMCSENT", "2018-05-01", "2018-06-01", "May 2018", "June 2018", "in"),
              ("10-year Treasury yield", "DGS10", "2018-06-01", "2018-07-02", "June 1, 2018", "July 2, 2018", "on"),
              ("WTI crude oil", "DCOILWTICO", "2018-06-01", "2018-07-02", "June 1, 2018", "July 2, 2018", "on"),
              ("Bitcoin", "CBBTCUSD", "2018-06-01", "2018-07-02", "June 1, 2018", "July 2, 2018", "on")]
    rows = []
    for subject, sid, d1, d2, p1, p2, preposition in topics:
        # Independent direct raw-value comparisons; never derive truth from parser output.
        raws = {o["date"]: o["value"] for o in evidence.snapshot(sid)["observations"]}
        a, b = Decimal(raws[d1]), Decimal(raws[d2])
        variants = [(f"The {subject} was higher {preposition} {p2} than {preposition} {p1}.", b > a),
                    (f"The {subject} was lower {preposition} {p2} than {preposition} {p1}.", b < a),
                    (f"The {subject} was above {b - Decimal('.125')} {preposition} {p2}.", True),
                    (f"The {subject} was above {b + Decimal('.125')} {preposition} {p2}.", False)]
        for text, truth in variants:
            result = analyze(text, grounder, evidence)
            expected = "SUPPORTED" if truth else "REFUTED"
            rows.append({"claim": text, "gold_label": expected, **result, "correct": result["prediction"] == expected,
                         "reference": {"series_id": sid, "date_a": d1, "a": str(a), "date_b": d2, "b": str(b)}})
    output = HERE / "results/real-observation-diagnostics.json"
    if output.exists():
        raise SystemExit("Refusing to overwrite diagnostics")
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "metrics": summarize(rows),
              "note": "24 newly generated date/predicate/threshold mutations, truth from raw FRED observations. Controlled regression test, not naturally sampled independent claims.",
              "results": rows}
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["metrics"]))
    if not all(r["correct"] for r in rows):
        raise SystemExit("A real-observation regression failed")


if __name__ == "__main__":
    main()
